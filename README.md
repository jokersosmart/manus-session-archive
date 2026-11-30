# Manus Session Archive

把 Manus 對話、工具執行紀錄與產出檔案固化到 GitHub，避免沙盒休眠或重置後消失。

## 為什麼需要這個

Manus 的雲端沙盒是易失的：任務結束後會休眠，長時間不用可能重置，只保留部分追蹤中的檔案。對話本身留在 Manus 裡，但「對話過程中產生的檔案、跑過的指令、當時的輸出」不會自動留存。

這個 repo 就是那些東西的歸檔處。

## 目錄結構

```
.
├── README.md                    ← 你在看的這份
└── sessions/
    └── <task_id>/               ← 一個 Manus 任務一個資料夾
        ├── README.md            ← 該次任務的摘要與導覽
        ├── conversation/
        │   ├── transcript.md    ← 人可讀的逐字稿（對話 + 工具呼叫）
        │   └── events.jsonl     ← 原始事件流（含完整工具參數與輸出）
        ├── artifacts/
        │   ├── deliverables/    ← 交付給使用者的最終檔案
        │   ├── research/        ← 過程中抓下來的原始資料
        │   ├── scripts/         ← 用過的腳本
        │   └── tests/           ← 測試腳本與執行結果
        ├── logs/                ← 終端機完整輸出、工具日誌、shell history
        └── meta/
            ├── environment.md   ← 當時的執行環境
            ├── event-stats.json ← 事件類型統計
            └── file-index.md    ← 檔案清單與大小
```

## 已歸檔的 Session

| Task ID | 標題 | 日期 | 檔案數 |
|---|---|---|---|
| [`uQqUYskX5BCTpAngGwQAKf`](sessions/uQqUYskX5BCTpAngGwQAKf/) | 將榜單上的 10 個專案 Fork 到 GitHub | 2026-11-28 ～ 11-30 | 63 |

## 隱私處理

上傳前做過自動化脫敏，以下內容已被替換：

| 類型 | 替換為 |
|---|---|
| 電子郵件 | `[email-redacted]` |
| UUID（connector / account / file 識別碼） | `[uuid]` |
| 帶簽章的下載 URL 查詢字串 | `[signed-url-redacted]` |
| 沙盒主機名稱 | `[sandbox-host]` |

**絕對沒有上傳的檔案**（列在 `.gitignore`）：`.env`、`.user_env`、`.secrets/`、`.gdrive-rclone.ini`、`multiAccounts.json`、任何金鑰檔。

GitHub token 在對話紀錄裡本來就是遮蔽狀態（`ghu_****`），沒有實際值。

## 怎麼讀

想快速了解某次做了什麼 → 開該 session 的 `README.md`。

想看完整對話與當時的指令 → `conversation/transcript.md`。

想程式化分析 → `conversation/events.jsonl`，一行一個事件，格式見檔案首行的 metadata。

## 新增 session

每個新任務建立 `sessions/<task_id>/` 並沿用相同結構即可。Task ID 可以從 Manus 的任務網址取得（`manus.im/app/<task_id>`）。
