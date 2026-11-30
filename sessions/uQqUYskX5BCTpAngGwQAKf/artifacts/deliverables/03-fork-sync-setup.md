# GitHub Actions 自動同步 10 個 fork：設定與維運

搭配檔案：`02-sync-forks.yml`

## 先講一個會讓你做白工的陷阱

大多數教學會叫你「把 workflow 放進每個 fork，讓它自己同步自己」。**這個做法在 GitHub 的 fork 機制下會失效**，原因很具體：

GitHub 同步 fork 用的 API 是 `POST /repos/{owner}/{repo}/merge-upstream`，它**只做 fast-forward**。一旦你在 fork 上新增任何提交——包括那個 workflow 檔案本身——fork 分支就與上游分歧，API 會回傳 `409 Conflict: not a fast forward`，之後永遠同步不了。

也就是說：**加了 workflow 的那一刻，你就失去了自動同步的能力。**

所以正確架構是「**一個中央控管 repo + 一個能存取全部 fork 的 token**」，讓 fork 保持乾淨（零提交）。這是我下面給你的版本。

## 架構長什麼樣子

```
jokersosmart/fork-sync          ← 中央控管（只有這個 repo 有 workflow）
├── .github/workflows/sync-forks.yml
└── secret: FORK_SYNC_TOKEN     ← 能寫入下面 10 個 repo

jokersosmart/t3code             ← 保持乾淨，零本地提交
jokersosmart/VIctory
jokersosmart/Claude-BugHunter
jokersosmart/orca
jokersosmart/ARTEX
jokersosmart/rea
jokersosmart/xcl
jokersosmart/dsh-our-free-model-backup
jokersosmart/firecrawl
jokersosmart/google-qr-sms-helper
```

每天 23:23（台北時間）跑一次，逐一比對 fork 與上游的 HEAD SHA，落後就呼叫 `merge-upstream` 快轉。結果輸出一張表在 Actions 的 Summary 頁。

## 設定步驟

### 步驟 1：建一個 Fine-grained PAT

到 GitHub → Settings → Developer settings → **Personal access tokens → Fine-grained tokens** → Generate new token。

關鍵設定：

| 欄位 | 值 | 為什麼 |
|---|---|---|
| Token name | `fork-sync` | 方便日後辨識與撤銷 |
| Expiration | 90 天（或更短） | 見下方「維運」關於過期的提醒 |
| Repository access | **Only select repositories** → 勾選那 10 個 fork | 不要用 All repositories，最小權限 |
| Permissions → Contents | **Read and write** | 同步需要寫入分支 |
| Permissions → Metadata | Read-only（自動帶上） | 必要 |

**不要用 classic token。** Fine-grained 可以精準限定到這 10 個 repo，外洩時的爆炸半徑小得多。

### 步驟 2：建中央控管 repo

```bash
gh repo create fork-sync --private --description "Sync my forks with upstream"
```

公開也可以（workflow 檔案本身不含機密，token 存在 Secret 裡），但這種維運性質的 repo 用 private 比較乾淨。依你的偏好要公開的話，把 `--private` 拿掉即可。

### 步驟 3：把 workflow 放進去

```bash
git clone https://github.com/jokersosmart/fork-sync.git
cd fork-sync
mkdir -p .github/workflows
cp /path/to/02-sync-forks.yml .github/workflows/sync-forks.yml
git add . && git commit -m "Add fork sync workflow" && git push
```

### 步驟 4：設定 Secret

```bash
gh secret set FORK_SYNC_TOKEN --repo jokersosmart/fork-sync
# 貼上剛才的 PAT，按 Enter
```

或在網頁：repo → Settings → Secrets and variables → Actions → New repository secret。

### 步驟 5：手動跑一次驗證

```bash
gh workflow run sync-forks.yml --repo jokersosmart/fork-sync -f mode=report-only
gh run watch --repo jokersosmart/fork-sync
```

**先跑 `report-only`**，它只比對不變更，可以確認 token 權限正確、10 個 repo 都讀得到。確認無誤再跑 `fast-forward`。

## workflow 的三個輸入

| 輸入 | 用途 |
|---|---|
| `repos` | 只處理指定 repo，例如 `orca,firecrawl`。空白 = 全部 |
| `mode` | `fast-forward`（真的同步）或 `report-only`（只檢查） |
| `force` | 分歧時硬重置。**破壞性**，會丟棄 fork 上的提交 |

`force` 的實作是 `git reset --hard upstream/main` + `push --force-with-lease`。只有在你確定 fork 上沒有要保留的東西時才用。

## 輸出長什麼樣

每次執行會在 Actions 的 Summary 產生一張表：

| Repo | 結果 | 說明 |
|---|---|---|
| t3code | synced | 快轉到 ec111d0 |
| VIctory | up-to-date | 已最新（63bcca4） |
| ... | | |

結果代碼的意義：

| 代碼 | 意義 | 需要處理 |
|---|---|---|
| `synced` | 成功快轉到上游 | 否 |
| `up-to-date` | 與上游完全一致 | 否 |
| `behind` | 落後，但 `report-only` 模式不動作 | 否（下次會同步） |
| `ahead` | fork 有額外提交，但**沒有落後**上游 | 是（fork 已不乾淨，之後無法快轉） |
| `diverged` | 雙方各有新提交 | 是（需人工或用 `force`） |
| `force-reset` | 分歧後被硬重置到上游 | 否（但 fork 上的提交已消失） |
| `skipped` | 不是 fork，沒有上游 | 否 |
| `error` | 讀取失敗、權限不足、上游消失 | 是 |

`ahead` 這個狀態值得特別注意：它不是錯誤，但代表你的 fork 從此刻起再也無法自動快轉。如果你看到它，通常意味著你（或某個工具）曾經在 fork 上提交過東西。

只要出現 `ahead`、`diverged` 或 `error`，該次執行會標記警告，不會靜默失敗。

### 為什麼要用 compare API 而不是只看 `merge-upstream`

這裡有個容易踩的坑：`merge-upstream` 在「fork 超前上游」時**不會報錯**，而是回傳 `merge_type: "none"` 加一句「This branch is not behind the upstream」。如果只憑這個回應判斷，你會把「fork 已經髒了」誤讀成「已最新」。

所以腳本會先用 `compare` API 取得真正的關係（`identical` / `ahead` / `behind` / `diverged`），只有在 `behind` 時才呼叫 `merge-upstream`。這樣分類才準確，也少一次不必要的寫入。

## 維運要點（這些是實際會咬人的地方）

**1. 排程會延遲，不要當成精確時鐘。** GitHub 的 cron 在尖峰時段常延遲 10–30 分鐘，偶爾更久。我把時間設在 `23 15 * * *`（UTC）＝台北 23:23，刻意避開整點。

**2. 公開 repo 閒置 60 天會被停用排程。** GitHub 官方行為：公開 repo 若 60 天沒有任何活動，scheduled workflow 會被自動停用。這個 repo 平常不會有提交，所以如果你選了公開，建議每月手動觸發一次，或加一個每月自動 commit 的空動作。選 private 可以避開這個限制。

**3. PAT 會過期。** 過期後 workflow 會以 `error` 結束（權限不足），不會壞掉但也不會同步。建議在到期前 2 週的行事曆提醒，或改用 GitHub App（複雜度高，個人用 PAT 就夠）。

**4. 上游刪庫或改名會讓該 repo 永久失敗。** 這次的 `dsh-our-free-model` 就是活例子——原始 `Ebony-Vinyl/dsh-our-free-model` 已經 404，你的 fork 指向的是 `Curvity/dsh-our-free-model-backup` 鏡像。如果那個鏡像也消失，這條就會一直回 `error`，這時要手動改 fork 的上游或直接刪掉。

**5. fork 一旦有提交，就無法再快轉。** 只要上游之後也前進，狀態就會從 `ahead` 變成 `diverged`，只能靠 `force` 硬重置（等於丟掉你改的東西）。所以如果你之後想在某個 fork 上真的改東西，正確做法是**不要直接改 fork**，而是 clone 下來推到一個新的獨立 repo（非 fork），在那裡改。fork 保持唯讀，才能持續同步。

## 替代方案（不想要 PAT 的話）

**A. 本機指令，手動跑**

```bash
gh repo sync jokersosmart/t3code --source pingdotgg/t3code
```

一行一個，或寫成迴圈。適合你本來就每天開終端機的人。

**B. Windows 工作排程器 + 本機腳本**

把下面的 `.ps1` 掛到工作排程器每天跑，完全不需要 GitHub Actions 或 PAT（用你本機已登入的 `gh`）：

```powershell
$repos = @{
  "t3code"                  = "pingdotgg/t3code"
  "VIctory"                 = "Marvisak/VIctory"
  "Claude-BugHunter"        = "elementalsouls/Claude-BugHunter"
  "orca"                    = "stablyai/orca"
  "ARTEX"                   = "BaaRai/ARTEX"
  "rea"                     = "morluto/rea"
  "xcl"                     = "xcl-dev/xcl"
  "dsh-our-free-model-backup" = "Curvity/dsh-our-free-model-backup"
  "firecrawl"               = "firecrawl/firecrawl"
  "google-qr-sms-helper"    = "havenicec/google-qr-sms-helper"
}

foreach ($name in $repos.Keys) {
  $src = $repos[$name]
  $out = gh repo sync "jokersosmart/$name" --source $src 2>&1
  Write-Host "$name : $out"
}
```

缺點：電腦沒開就不會跑。

**C. 每個 fork 各放一份 workflow** — 前面說明過，會導致分歧、失去同步能力，不建議。

## 我已經幫你做的事

- 確認 10 個 fork 的預設分支都是 `main`、上游都還在、沒有被 archive。
- 實測 `merge-upstream` API 在你這 10 個 repo 上的行為（含「已最新」與「快轉成功」兩種回應）。
- 把 workflow 的腳本抽出來，用真實 API 跑過這些情境，全部通過：
  - `report-only` 全跑（10 個）
  - `fast-forward` 全跑
  - 只指定部分 repo（`orca,firecrawl`）
  - `identical` 分類（全部已最新）
  - `behind` → 快轉（`t3code`、`xcl` 當時確實落後，已同步）
  - `ahead` 分類（在 `google-qr-sms-helper` 上刻意製造一個提交，確認被正確標記為 `ahead` 而不是 `up-to-date`）
  - force 重置的 git 序列（`reset --hard` + `push --force-with-lease`）實際跑通，並把上述測試提交清掉、確認 fork 回到與上游相同的 SHA

測試過程中對 `google-qr-sms-helper` 的暫時提交已經完全移除，該 fork 目前與上游一致（`5ea1fd6`）。

你只要做步驟 1–4，把 PAT 填進去就會開始跑。
