# T3 Code vs Orca：架構、設定檔與流程適配分析

> 依據：兩個 repo 的 main 分支原始碼與官方文件（2026-11-29）。T3 Code 38,644 個檔案 / 1.1GB；Orca 41,646 個檔案 / 3.7GB。

## 一句話講完差異

**T3 Code 是「一個介面管多個 agent」，Orca 是「一隊 agent 幫你跑」。** 前者解決「上下文分散」，後者解決「人手不足」。

這個差異不是行銷話術，是寫在架構裡的：T3 Code 的重心是 `apps/server`（狀態與 session 的擁有者），Orca 的重心是 workspace（git worktree）與 bots（派工鏈）。

![T3 Code 與 Orca 架構對照](arch.png)

## 架構對照

### T3 Code：server-centric

```
apps/desktop   Electron 外殼
apps/server    真正的核心：session、狀態、遙測、排程
apps/web       瀏覽器版
apps/mobile    iOS / Android
packages/shared 共用型別與工具
infra/relay    T3 Connect 中繼（讓手機穿透 NAT）
native/        原生模組
```

關鍵設計：**伺服器擁有狀態，客戶端是薄的。** 所有 session 存在伺服器的 `statev2.sqlite`，desktop / web / mobile 都只是同一份資料的視圖。所以你在桌機開的 thread，手機打開就是同一條，不需要同步邏輯。這也解釋了為什麼它的行動版體驗相對完整——不是遠端桌面串流，是原生客戶端接同一台伺服器。

內部用 Effect（`docs/internals/02_effect-services.md`）做服務層，provider 以 driver 形式接入（`codex`、`claudeAgent`、`cursor`、`grok`、`opencode`、`antigravity`、`fx`、`kiro`、`pi`、`muse`、`acpRegistry`）。你的 Claude Code、Codex、Antigravity 都是同一層的 driver，所以「同一個 thread 中途換模型、讓 Claude 把任務交給 Codex」在架構上是成立的，不是拼湊出來的。

### Orca：worktree-centric

```
src/main       Electron 主行程，極重：daemon、pty、ssh、persistence、telemetry
src/renderer   介面
mobile/        行動版
cloud/         relay、assignment、regional-rehome（多區域調度）
config/        build 腳本、ast-grep 規則、benchmarks
docs/site      Nextra 文件站
```

關鍵設計：**每個 workspace 是一個 git worktree，每個 bot 是一個有身分的 agent。** Bot 從 Slack / Linear / GitHub Issue 接單，coordinator 拆任務，worker agents 各自開 workspace 平行做，最後回到 review 流程。

它的能力邊界比 T3 Code 寬很多：SSH worktree、Remote Orca Server、每個 workspace 一台 cloud VM、plugin 系統（alpha）、瀏覽器、終端機（吃 Ghostty / Warp 主題）、語音輸入（本地模型）、Artifacts 分享、GitHub / GitLab / Linear / Jira / Bitbucket 審查整合。

代價是複雜度。Orca 的 `src/main` 底下光 telemetry 就有 20 幾個檔案、consent 邏輯獨立成模組，這種規模意味著「能調的東西多，但也要調得多」。

## 設定檔對照（你問的重點）

| 面向 | T3 Code | Orca |
|---|---|---|
| 全域設定 | `~/.t3/userdata/settings.json`（`T3CODE_HOME` 可改） | App 內 Settings 面板（`~/.orca/keybindings.json` 為快捷鍵） |
| 專案設定 | `t3.json`（repo 根目錄，可 commit） | `orca.yaml` + `.worktreeinclude`（repo 根目錄，可 commit） |
| 專案設定的內容 | scripts（setup/dev/test/clean）、worktree 預設、icon、多 repo 設定 | setup/archive 腳本、defaultTabs、sharedDirectories、environmentRecipes、issueCommand |
| 設定優先序 | 專案覆寫 → 環境設定 → `t3.json` → 內建預設 | Settings → `orca.yaml` → `.worktreeinclude`（依項目各自決定來源） |
| 本機覆寫檔 | — | `.orca/issue-command`（覆寫 YAML 的 issue 範本） |
| 企業/強制政策 | `policy.json`（Windows 在 `C:\Program Files\T3Code\`，另有 GPO / macOS mobileconfig） | 未見對等機制 |
| 環境變數 | `T3CODE_*`、`DO_NOT_TRACK` | `ORCA_*`、`DO_NOT_TRACK` |
| 遙測開關 | **只能**用環境變數或政策檔，App 內沒有產品遙測開關 | App 內 Settings → Privacy 可關，另有環境變數 |
| 設定可檢視性 | `t3 policy settings` 會列出所有可管理路徑與預設值 | 分散在 Settings 各 pane，靠 `Cmd-,` 搜尋 |

兩邊都把「專案級設定」做成可 commit 的檔案，這點設計理念一致，也都是好事——團隊可以共享 setup 腳本。差別在 T3 Code 多了一層企業政策（MDM/GPO），Orca 沒有；Orca 多了本機覆寫檔（`.orca/issue-command`），T3 Code 沒有。

**對你的實務意義：** 如果你只有自己一台 Windows，這些差異影響不大。但 T3 Code 的政策檔機制意味著「你可以把某個設定鎖死到自己都改不掉」，這對遙測這種東西很有用（見 `01-t3code-telemetry-off.md`）。

## 遙測設計的哲學差異

這部分值得單獨看，因為它反映了兩邊對「使用者信任」的假設。

**T3 Code：預設開，靠環境變數或企業政策關，App 內不給開關。** 它的內部文件寫得很明確：安裝 ID 是隨機產生再雜湊，不准從 OpenAI / Claude 的登入檔推導身分，事件只送封閉枚舉（provider、catalog model、reasoning effort、permission mode、回合結果、時長、token 數）。設計上克制，但**把控制權放在 App 外面**。

**Orca：預設開，但 App 內給你一個開關，而且同意邏輯寫成獨立模組。** `src/main/telemetry/consent.ts` 的註解直接寫「環境變數/CI 覆寫永遠不會改動已保存的偏好，所以移除變數就會還原使用者的意圖」。它甚至會偵測 `DO_NOT_TRACK` 傳了非法值（例如 `DO_NOT_TRACK=yes`）並警告你「這不是可辨識的真值」。送到 PostHog Cloud 美國區。

我的判讀：**Orca 在「尊重使用者意圖」這件事上做得更細，T3 Code 在「資料最小化」的紀律上寫得更嚴。** 兩者都不是惡意，但如果你在意的是「我要能隨時自己關掉」，Orca 的體驗好得多；如果你在意的是「就算關不掉也不要送太多」，T3 Code 的欄位設計更保守。

## 對你日常流程的適配

先講前提：你的情境是 **Windows 桌機、手上有 Codex / Claude Code / Antigravity 三個訂閱、希望換著用而不斷上下文、手機也要能接續**。以下評分是我的判斷，不是客觀事實。

| 維度 | T3 Code | Orca | 說明 |
|---|---|---|---|
| 多 agent 切換、上下文延續 | 5 | 4 | T3 的 driver 抽象就是為此設計；Orca 也能換，但它的單位是 workspace 不是 thread |
| 跨裝置一致（手機/網頁） | 5 | 4 | T3 的狀態在伺服器，客戶端是視圖；Orca 有行動版與配對，但重心在派工通知 |
| 大量並行派工 | 3 | 5 | Orca 的 coordinator + worker + bots 是核心功能；T3 有 subagents 但層級較淺 |
| PR / 議題追蹤整合 | 3 | 5 | Orca 直接接 GitHub / GitLab / Linear / Jira / Bitbucket |
| Windows 成熟度 | 4 | 3 | 兩邊都支援 Windows，但 Orca 文件大量以 macOS 快捷鍵與路徑書寫，setup 腳本在原生 Windows 走 `.cmd` 規則 |
| 資源佔用（越輕越好） | 4 | 2 | repo 1.1GB vs 3.7GB；Orca 功能面大得多 |
| 可控性 / 自架 / 隱私 | 4 | 3 | T3 有企業政策可硬鎖；Orca 有 App 內開關但無政策層 |
| 上手成本（越低越好） | 4 | 2 | Orca 的概念（bot、coordinator、workspace、artifact、plugin）需要時間內化 |

### 我的建議：分兩階段，不要同時日常化

**第一階段（現在～2 週）：T3 Code 當唯一入口。**

理由很直接——你原本的痛點是「三個 agent 換著用、上下文會斷」，這是 T3 Code 的設計中心，而 Orca 的設計中心是「派工」，不是「接續」。用錯工具解錯問題，會讓你覺得兩個都不好用。

具體做法：把三個 provider 都接上，固定一個專案跑一週，觀察三件事——(1) 你實際切換模型的頻率有多高、(2) 你有多常在手機上接手、(3) 換 agent 時有沒有真的保住上下文。這三題的答案決定 T3 Code 對你有沒有價值。

**第二階段（第 3 週起）：只有當你出現「批次任務」需求時，才啟用 Orca。**

判準很明確：當你開始覺得「這件事我不想自己做，想丟出去然後去看別的東西」——那才是 Orca 的場景。它的 Slack / Linear / GitHub 接單、coordinator 拆任務、worker 平行跑、回來給你 review，是為這種工作流設計的。

如果你兩週後發現自己根本沒有批次任務，那 Orca 對你就是過重的工具，留著 fork 觀望就好。

### 兩個一起跑的風險

- **搶同一批 CLI 的登入狀態。** 兩邊都是驅動你本機已登入的 Claude Code / Codex。同時開可能互相干擾 session 檔（Orca 有帳號切換功能，會改動 `agy` 的共用登入，這點在 Antigravity 上尤其要小心）。
- **worktree 歸屬混亂。** T3 在 `~/.t3/worktrees`，Orca 有自己的 workspace 目錄。同一個 repo 在兩邊各開一份 worktree，很容易忘記哪個 branch 在哪。
- **兩個常駐伺服器。** 兩邊都會跑背景行程，Windows 上會有兩套 daemon 搶資源。

建議：**同一個 repo 同一時間只給一個工具管。** 要並存就分工，例如 repo A 用 T3 Code 日常開發，repo B 用 Orca 跑批次任務。

## Windows 具體注意事項

**T3 Code：**
- 安裝：`winget install T3Tools.T3Code`（或 `scoop install extras/t3code`）
- 環境變數設定後必須完整重啟（含系統匣與背景服務），只關視窗無效
- 有 WSL 整合，可在 Settings → Sharing & access 選一個 distro 讓 agent 跑在裡面
- 遙測關閉細節見 `01-t3code-telemetry-off.md`

**Orca：**
- 支援原生 Windows，terminal 可選 PowerShell 或 CMD
- 但 setup 腳本在原生 Windows 走 `.cmd` 規則，**不是** PowerShell。想用 POSIX shell 語法要裝 Git Bash 並設好，否則腳本會在執行任何指令前就被拒絕
- 文件大量使用 `Cmd` 快捷鍵與 macOS 路徑，閱讀時要自行換算
- 資源佔用較高，建議先確認機器記憶體足夠（它同時跑 Electron + 多個 agent 行程）

## 最後一句

如果你只能留一個，留 T3 Code——它直接對應你現在的問題。

如果你之後發現自己一直在「派工」而不是「寫程式」，那時候再認真搬去 Orca，而且屆時你對 agent 工作流的理解會讓 Orca 的學習成本低很多。現在就同時上兩套，最可能的結果是兩套都只用到三成。
