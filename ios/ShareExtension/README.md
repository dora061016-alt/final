# Share Extension：在 IG／脆按「分享」存進 App

在 IG、脆（Threads）、Safari、Google 地圖按「分享」→ 選「存到收藏」→ 連結送到後端 `POST /import` →
後端讀貼文內文 → AI 自動整理店名、分類、地址、營業時間 → 打開 App 的地圖就看得到。

| 檔案 | 內容 |
|---|---|
| `ShareViewController.swift` | 讀分享進來的連結和文字、送給後端、顯示「存到收藏中… / 已存到收藏 / 沒有存成功」 |
| `Info.plist` | 什麼時候出現在分享選單（有網址或文字時）、允許連到區網的後端 |

連線共用主 App 的 `ios/RoutePlanning/APIClient.swift`，後端 IP 只要在那裡改一次。
沒有用 App Groups，免費的 Personal Team 帳號也能裝。

---

## 在 Xcode 加進專案（要在 Mac 上做，大約 10 分鐘）

主 App 要先能跑（見 [ios/RUN_ON_IPHONE.md](../RUN_ON_IPHONE.md)）。

### 1. 新增 Share Extension target

1. Xcode 選單 **File → New → Target…**
2. 選 **iOS → Share Extension** → Next
3. Product Name 填 `ShareExtension`，Language 選 **Swift** → Finish
4. 跳出「Activate "ShareExtension" scheme?」→ 按 **Activate**

左邊會多一個 `ShareExtension` 資料夾，裡面有自動產生的 `ShareViewController.swift`、`MainInterface.storyboard`、`Info.plist`。

### 2. 換成我們的檔案

1. 在 Xcode 左邊，把自動產生的 **`ShareViewController.swift`** 和 **`MainInterface.storyboard`** 刪掉（右鍵 → Delete → **Move to Trash**）
2. 把 GitHub 上的 `ios/ShareExtension/ShareViewController.swift` 從 Finder 拖進 Xcode 的 `ShareExtension` 資料夾
   - 勾 **Copy items if needed**
   - Targets **只勾 `ShareExtension`**（不要勾主 App）
3. 打開 Xcode 裡的 `ShareExtension/Info.plist`（右鍵 → Open As → Source Code），
   把內容整個換成 GitHub 上 `ios/ShareExtension/Info.plist` 的內容

### 3. 讓 Share Extension 也用 APIClient.swift

1. 在 Xcode 左邊點 **`APIClient.swift`**
2. 右邊面板（沒看到就按右上角的 □ 圖示）→ **Target Membership**
3. 主 App 原本就勾著，**再勾 `ShareExtension`**

### 4. 設定 ShareExtension target

點最上面的專案 → TARGETS 選 **ShareExtension**：

| 分頁 | 設定 |
|---|---|
| General → Display Name | `存到收藏`（分享選單上顯示的名字） |
| General → Minimum Deployments | iOS 17.0（跟主 App 一樣） |
| Signing & Capabilities → Team | 選跟主 App 同一個 Personal Team |

### 5. 執行

1. 上方的 scheme 選回 **主 App**（不是 ShareExtension），按 ▶
   — Share Extension 會跟著主 App 一起裝進手機／模擬器
2. 後端要開著（`--host 0.0.0.0`），AI worker 也要開著，才會自動整理店名

---

## 測試

**模擬器**（模擬器沒有 IG、脆，用 Safari 測）：
1. 打開 Safari，輸入一篇脆文網址，例如 `https://www.threads.com/@jack_food_diary/post/Dgm0UCYAfvt`
2. 按下方的分享按鈕 → 在 App 那一排找「存到收藏」
3. 看到「已存到收藏」→ 等幾秒 → 打開我們的 App，地圖頁下拉重新整理

**iPhone**：
1. 打開 IG 或脆，找一篇介紹店家的貼文
2. 按 **分享**（紙飛機或箭頭）→ **分享到… / 更多**（打開 iOS 的分享選單）
3. 選「存到收藏」

第一次在分享選單找不到的話：App 那一排滑到最右邊 → **更多** → 把「存到收藏」打開（也可以拖到前面）。

---

## 常見問題

| 狀況 | 原因／解決方法 |
|---|---|
| 分享選單沒有「存到收藏」 | 1. 滑到最右邊 → 更多 → 打開它　2. 確認是用 **主 App** 的 scheme 按 ▶ 裝的 |
| 顯示「連不到後端」 | 跟主 App 一樣：後端沒開、`APIClient.swift` 的 IP 不對、手機跟電腦不在同一個 Wi-Fi |
| 第一次分享沒反應 | iOS 可能在問「允許尋找區域網路上的裝置」，按允許後再分享一次 |
| Build 失敗：`Cannot find 'API' in scope` | 第 3 步沒做：`APIClient.swift` 的 Target Membership 要勾 ShareExtension |
| Build 失敗：storyboard 找不到 | 第 2 步：`Info.plist` 還是舊的（裡面有 `NSExtensionMainStoryboard`），換成我們的 |
| 存成功但地圖上沒有 | AI worker 沒開（Mac：`python3 ai/worker.py --watch 10`），或店家還沒有座標 → 看「待確認」頁 |
| 顯示「這篇之前存過了」 | 正常：同一篇不會存兩次 |
