# T3 Code 遙測關閉指南（Windows 實作版）

> 依據：`pingdotgg/t3code` 的 `docs/user/telemetry.md`、`docs/internals/08_product-analytics.md`、`docs/user/managed-policy.md`、`apps/server/src/telemetry/AnalyticsService.ts`、`apps/server/src/config.ts`（2026-11-29 的 main 分支）

## 先講結論：影片那句「要改設定檔才關得掉」只對一半

T3 Code 的產品遙測**沒有桌面版的 App 內開關**，這點影片說對了。但「改設定檔」這個描述會讓你找錯地方，因為：

- `settings.json`（你的個人設定檔）裡**根本沒有 telemetry 這個鍵**。我翻了 `packages/shared/src/serverSettings.ts`，裡面沒有任何 telemetry 或 analytics 欄位。
- 真正能關掉的是**兩個地方**：環境變數，或**企業政策檔 `policy.json`**。後者才是影片講的「設定檔」，而它是一個給 IT 大量部署用的機制。

所以正確做法是「環境變數為主、政策檔為輔」，不是去改 `settings.json`。

## 你的設定檔到底在哪

T3 Code 的資料根目錄叫 `t3-home`，預設是 `~/.t3`（可用 `T3CODE_HOME` 或 `--base-dir` 覆寫）。裡面再分 `userdata/`（正式版）或 `dev/`（開發模式）。

Windows 上實際路徑：

```
C:\Users\<你的帳號>\.t3\userdata\
├── settings.json        ← 個人設定（沒有 telemetry 鍵）
├── keybindings.json     ← 快捷鍵
├── anonymous-id         ← 遙測用的隨機安裝 ID（SHA-256 雜湊後才送出）
├── statev2.sqlite       ← 對話、專案、狀態資料庫
├── logs\                ← 伺服器日誌
└── secrets\             ← 憑證
```

先確認一下你的目錄長什麼樣子：

```powershell
Get-ChildItem "$env:USERPROFILE\.t3\userdata" | Select-Object Name, Length, LastWriteTime
```

如果你之前用 `T3CODE_HOME` 改過路徑，就看那個路徑下的 `userdata\`。

## 步驟一：設定環境變數（最輕量、可逆、立刻生效）

官方支援兩個變數，`DO_NOT_TRACK` 優先於 `T3CODE_TELEMETRY_ENABLED`。我建議**兩個都設**，原因見下方「為什麼兩個都設」。

用 PowerShell 設成使用者層級（不需要管理員）：

```powershell
[Environment]::SetEnvironmentVariable("DO_NOT_TRACK", "1", "User")
[Environment]::SetEnvironmentVariable("T3CODE_TELEMETRY_ENABLED", "false", "User")
```

不想用指令的話：`Win + R` → `sysdm.cpl` → 進階 → 環境變數 → 上方「使用者變數」→ 新增這兩筆。

**關鍵：一定要完整重啟。** 只關視窗不夠，T3 Code 桌面版背後有一個常駐的伺服器行程，它才是真正送資料的那一方。請從系統匣圖示完全退出，或執行：

```powershell
t3 service restart
```

（`t3` 指令若還沒裝，桌面版可以在 Settings → About → t3 command 按 Add to PATH。）

**為什麼兩個都設：** `DO_NOT_TRACK=1` 是社群標準，會同時關掉「產品使用事件」和「T3 Connect 中繼連線追蹤（送到 Axiom）」。`T3CODE_TELEMETRY_ENABLED=false` 是 T3 自己的旗標。兩個一起設，未來若某一邊的判斷邏輯改動，你還有另一道防線。實作上 `AnalyticsService.ts` 會讀 `T3CODE_TELEMETRY_ENABLED`，而 `otelEnvironment` 的 `isDoNotTrackSet` 管 `DO_NOT_TRACK`，兩者是不同程式路徑。

## 步驟二：驗證真的沒送出去（重點，別只按了設定就相信）

這一步多數教學會跳過。我的建議是「先證明它會送，再證明它不送」，否則你無法分辨「關掉了」和「壞掉了」。

**2-1 先看它平常會連哪裡：**

```powershell
Resolve-DnsName ingest.t3.codes
```

**2-2 用 Windows 防火牆做外部封鎖（需要管理員 PowerShell）：**

```powershell
$ips = (Resolve-DnsName ingest.t3.codes -Type A | Where-Object IPAddress).IPAddress
New-NetFirewallRule -DisplayName "Block T3 Code telemetry" `
  -Direction Outbound -Action Block -RemoteAddress $ips -Profile Any
```

這是「不信任應用層開關」的做法。就算 T3 Code 某次更新繞過了環境變數判斷，封包還是出不去。

**2-3 更徹底但比較粗暴：改 hosts 檔**

用管理員權限編輯 `C:\Windows\System32\drivers\etc\hosts`，加一行：

```
0.0.0.0 ingest.t3.codes
```

缺點是 `0.0.0.0` 會讓連線立刻失敗，有時會在日誌裡留下重試紀錄。防火牆封鎖比較乾淨。

**2-4 確認功能沒被連帶影響：** 開一個 thread、跑一次 agent、看 diff，都正常就代表只擋到遙測，沒擋到 agent 本身（agent 走的是各家 CLI 自己的連線，跟 `ingest.t3.codes` 無關）。

要移除封鎖：

```powershell
Remove-NetFirewallRule -DisplayName "Block T3 Code telemetry"
```

## 步驟三（可選）：政策檔硬鎖，連自己都改不掉

如果你想要「就算哪天手滑打開也關不掉」的等級，用 managed policy。這是企業 MDM 用的機制，但個人機器一樣能用。

政策檔內容（最小可用）：

```json
{
  "schemaVersion": 1,
  "organization": "Personal",
  "limits": {
    "telemetry": false
  }
}
```

放到這個位置（**需要管理員權限寫入**）：

```
C:\Program Files\T3Code\policy.json
```

先驗證再部署，這步不能省：

```powershell
t3 policy check policy.json
```

重啟後確認伺服器真的讀到了：

```powershell
t3 policy show
```

**這裡有兩個會讓你開不了 App 的坑，官方文件明講：**

1. 政策檔有錯、有未知鍵、或版本比 App 新，T3 Code 會**拒絕啟動**。所以務必先 `t3 policy check`。
2. **同時存在原生政策（登錄檔/GPO）和政策檔，會導致無法啟動。** 二選一，不要都設。

如果你之前設定過登錄檔政策，位置在 `HKLM\SOFTWARE\Policies\T3Tools\T3Code` 的 `Policy` 值（REG_SZ，單行 JSON）。要改用檔案版之前，先把這個值刪掉。

移除政策檔就會還原成你自己的設定，所以這個做法本身是可逆的。

## 步驟四：這四個開關跟遙測是分開的，別漏掉

這是影片沒提、但實際上更影響隱私的部分。關掉 telemetry **不會**關掉下面這些：

| 項目 | 位置 | 會送出什麼 | 怎麼關 |
|---|---|---|---|
| **Publish agent activity** | Settings → Sharing & access | 專案名稱、thread 標題、模型名稱、回合狀態，送到 T3 Connect 中繼站 | 直接在 host 上關掉 |
| **Agent feedback** | Settings → Labs → Agent feedback | 預設 Off。設成 Automatic 會送「問題類型 + 工具名稱」；設成「When I ask」才會在你批准後送對話內容（上限 16KB，會先遮蔽路徑與敏感字串） | 保持 Off |
| **行動版診斷** | 手機 App → Settings → About → Diagnostics | 崩潰報告、連線追蹤，兩個獨立開關 | 各自關閉 |
| **T3 Connect 連線追蹤** | 伺服器端 | 連線計時、請求路徑、環境/thread ID、錯誤類型，送到 Axiom | `DO_NOT_TRACK=1` 或 `T3CODE_OTEL_SDK_DISABLED=1` |

其中 **Publish agent activity 最值得注意**：它送的是「你在做什麼專案、thread 叫什麼名字」，資訊密度比遙測高得多，而且它明確不受 telemetry 開關管轄。

另外，`policy.json` 的 `telemetry: false` **不控制** `app.t3.codes`（網頁版）和行動版。這兩邊要各自處理。

## 你不會失去什麼

關掉遙測**不影響**你自己把診斷資料導到自己的 OpenTelemetry collector。那是另一套機制（Settings → Maintenance → Diagnostics，填 OTLP HTTP endpoint 例如 `http://localhost:4318/v1/traces`），跟廠商遙測無關。想留可觀測性又不想給資料，這是正解。

## 一頁摘要

```powershell
# 1. 關掉（使用者層級，免管理員）
[Environment]::SetEnvironmentVariable("DO_NOT_TRACK", "1", "User")
[Environment]::SetEnvironmentVariable("T3CODE_TELEMETRY_ENABLED", "false", "User")

# 2. 完全重啟（含系統匣與背景服務）
t3 service restart

# 3. 驗證（管理員）
$ips = (Resolve-DnsName ingest.t3.codes -Type A | Where-Object IPAddress).IPAddress
New-NetFirewallRule -DisplayName "Block T3 Code telemetry" -Direction Outbound -Action Block -RemoteAddress $ips -Profile Any

# 4. 別忘了另外關：Settings → Sharing & access → Publish agent activity
```

## 風險評估

老實說，T3 Code 的遙測在同类工具裡算**相對克制**：只送 provider、模型名稱、推理強度、權限模式、回合結果、時長、token 數，不送 prompt、回應、檔案內容、憑證；安裝 ID 是隨機產生再雜湊，不從你的 OpenAI 或 Claude 帳號推導（這點在 `docs/internals/08_product-analytics.md` 有明確的設計約束）。它甚至有一份內部文件寫著「不要從 provider 的登入檔推導身分」。

所以關掉與否，比較是「我不想要任何第三方回傳」的原則問題，而不是「這東西在偷你的程式碼」。真正該優先處理的是 `Publish agent activity` 和 agent feedback 那兩個。
