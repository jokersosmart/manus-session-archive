# 將榜單上的 10 個專案 Fork 到 GitHub

- **Task ID**：`uQqUYskX5BCTpAngGwQAKf`
- **期間**：2026-11-28 ～ 2026-11-30
- **任務網址**：https://manus.im/app/uQqUYskX5BCTpAngGwQAKf
- **事件數**：166（109 次工具呼叫、38 則對話）
- **執行環境**：Manus Cloud Sandbox（Ubuntu 24.04 / Python 3.12 / Node 22）

## 起點

一支 Instagram Reel（@wukongnotnull 的「GitHub 漲星週榜」）介紹了近 7 天星星漲最多的 10 個專案。使用者要求把這 10 個都 fork 到自己的 GitHub。

## 三次互動

**第一次：批次 fork（11-28）**
從 Reel 給的模糊名稱反查出 10 個真實 repo，全部 fork 到 `jokersosmart`。過程中發現兩個名稱已經失效——`dsh-our-free-model` 的原始 repo 被作者刪除（404），`ARTEX` 的原始 repo 也換手了——改以現存最活躍的鏡像與維護分支替代。

**第二次：遙測、自動同步、選型（11-29）**
三件事同時處理：查出 T3 Code 遙測的真實關閉方式（不是改 `settings.json`，而是環境變數或企業政策檔）；設計並實測一套 GitHub Actions 的 fork 同步機制；比較 T3 Code 與 Orca 的架構差異並給出選型建議。

**第三次：歸檔（11-30）**
就是這個資料夾——把整個 session 的對話、檔案與日誌備份上 GitHub。

## 這次留下的東西

### 交付文件（`artifacts/deliverables/`）

| 檔案 | 內容 |
|---|---|
| `01-t3code-telemetry-off.md` | T3 Code 遙測關閉指南，含 Windows 實作步驟、驗證方法、四個容易漏掉的獨立開關 |
| `02-sync-forks.yml` | 中央式 fork 同步 workflow（可直接放進 repo） |
| `03-fork-sync-setup.md` | workflow 的設定步驟、維運要點與替代方案 |
| `04-t3code-vs-orca.md` | 兩個工具的架構、設定檔與流程適配分析 |
| `arch.png` / `arch.mmd` | 架構對照圖 |

### 三個值得記住的結論

1. **T3 Code 的遙測沒有 App 內開關，`settings.json` 裡也沒有 telemetry 鍵。** 真正的控制點是 `DO_NOT_TRACK=1` / `T3CODE_TELEMETRY_ENABLED=false` 環境變數，或企業政策檔 `policy.json`。而比遙測更該關的是 `Publish agent activity`（會送專案與 thread 名稱）。

2. **自動同步的 workflow 不能放進 fork 本身。** 因為 GitHub 的 `merge-upstream` 只做 fast-forward，fork 上一旦有提交（包括 workflow 檔）就永久分歧。正確架構是中央控管 repo + fine-grained PAT。

3. **`merge-upstream` 在 fork「超前」上游時不會報錯**，而是回 `merge_type: "none"`。只憑這個回應會把「fork 已髒」誤讀成「已最新」，必須用 `compare` API 才能正確分類。

### 測試證據（`artifacts/tests/`）

workflow 的腳本不是寫完就交，而是抽出來用真實 API 跑過六種情境：report-only、fast-forward、部分 repo、identical、ahead、force 重置。其中在 `google-qr-sms-helper` 上刻意製造一個提交驗證 `ahead` 分類，測完再清除。

## 資料夾導覽

- `conversation/transcript.md` — 建議從這裡開始，可讀性最好
- `conversation/events.jsonl` — 需要完整工具參數與輸出時用這個
- `artifacts/research/raw/` — 當時從 GitHub 抓下來的原始文件（T3 Code 與 Orca 的 telemetry、settings、policy 等）
- `artifacts/research/*.txt.gz` — 兩個 repo 的完整檔案樹（各約 3.8 萬與 4.1 萬個檔案）
- `logs/terminal_full_output/` — 執行當下被截斷、但完整存檔的終端輸出

## 已知限制

- 逐字稿中的工具輸出為了可讀性有截斷（1200 字元），完整內容在 `events.jsonl`。
- 對話中的圖片與附件沒有下載，只保留文字與連結。
- 沙盒已休眠，部分當時的暫存檔案可能已不存在；這份備份是當時的快照。
