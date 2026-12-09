# 在 iPhone 上看到我們的 App

給用 Mac 的組員（黃子瑄）。照順序做，第一次大約 30～60 分鐘（大部分時間在等 Xcode 下載）。
**不用付費**：用一般的 Apple ID 就能裝到自己的 iPhone（App 每 7 天要重新安裝一次）。

做完會有一個 App，下方兩個分頁：**地圖與路線**、**待確認**（更正畫面）。

> 卡住的時候，把 Xcode 的錯誤訊息（紅色那行）截圖貼到群組。

---

## 第 0 步：準備

| 要有的東西 | 怎麼確認 |
|---|---|
| Xcode | Mac 的 App Store 搜尋 Xcode 安裝（很大，要十幾 GB） |
| 最新版程式 | VS Code 原始檔控制 → 同步變更（Pull） |
| iPhone 是 iOS 17 以上 | iPhone 設定 → 一般 → 關於本機 → iOS 版本 |
| 傳輸線 | 第一次裝到 iPhone 要用線接 Mac |

---

## 第 1 步：在 Mac 上啟動後端

開**兩個**終端機，在專案最外層 `final/` 執行：

**終端機 1：後端**
```
pip3 install -r backend/requirements.txt
python3 -m uvicorn finalproject1:app --reload --app-dir backend --host 0.0.0.0
```
- `--host 0.0.0.0` 是為了讓 iPhone 連得進來。**同一個 Wi-Fi 的人都能讀、改、刪資料**，只在自己家或熱點用，測完按 `Ctrl + C` 關掉
- 第一次 Mac 可能跳出「是否允許 Python 接受連入連線」→ 按**允許**

**終端機 2：AI 分類**（自動處理新分享進來的貼文）
```
pip3 install -r ai/requirements.txt
python3 ai/worker.py --watch 10
```

用瀏覽器打開 http://127.0.0.1:8000/docs 看得到 API 就代表後端好了。

**想先放一些資料看效果**：在 docs 頁面用 `POST /import`，`text` 填一段貼文，例如：
```json
{"text": "新竹散步\n🔎新竹城隍廟\n📍新竹市北區中山路75號\n🔎十八尖山\n📍新竹市東區寶山路", "source_app": "instagram"}
```
等 AI 分類處理完（終端機 2 會顯示 ✓），地圖上就會有這些店。

---

## 第 2 步：建立 Xcode 專案

1. 打開 Xcode → **Create New Project** → 上方選 **iOS** → **App** → Next
2. 填寫：
   - Product Name：`PlaceSaver`（隨意）
   - Team：先選 None，第 5 步再設定
   - Organization Identifier：`com.group15.你的英文名`（要獨一無二，例如 `com.group15.huang`）
   - Interface：**SwiftUI**，Language：**Swift**
3. Next → 存檔位置選 **`final/ios/`**
4. ⚠️ 下方 **「Create Git repository on my Mac」取消勾選**（專案已經有 Git 了）
5. 按 Create

**刪掉自動產生的兩個檔案**：左邊列表裡的 `ContentView.swift` 和 `PlaceSaverApp.swift` → 右鍵 → Delete → **Move to Trash**

**設定最低版本**：點左邊最上面的藍色專案圖示 → TARGETS 選 PlaceSaver → General → Minimum Deployments 選 **iOS 17.0**

---

## 第 3 步：把我們的程式加進來

在 Xcode 左邊列表，對 PlaceSaver 資料夾按右鍵 → **Add Files to "PlaceSaver"…**，選這三個資料夾：

| 資料夾 | 內容 |
|---|---|
| `final/ios/App/` | App 入口（兩個分頁） |
| `final/ios/RoutePlanning/` | 地圖與路線 |
| `final/ios/Correction/` | 更正畫面 |

加入時：
- **不要勾** 「Copy items if needed」（要直接用 Git 裡的檔案，大家改了才會同步）
- Added to targets 要**勾 PlaceSaver**

⚠️ 加完之後，在左邊找到 **`RoutePlanningDemoApp.swift`** → 點一下 → 右邊面板 Target Membership **取消勾選 PlaceSaver**。
（它是趙悅廷單獨測試用的，跟 `Group15App.swift` 一起留著會出現「多個 @main」的錯誤）

---

## 第 4 步：權限設定（Info）

點藍色專案圖示 → TARGETS 選 PlaceSaver → **Info** 分頁，在列表上按 `+` 新增：

| Key（打前幾個字就會出現） | Type | Value |
|---|---|---|
| `Privacy - Location When In Use Usage Description` | String | 用來規劃從你目前位置出發的路線 |
| `Privacy - Local Network Usage Description` | String | 連到組員電腦上的測試伺服器 |
| `App Transport Security Settings` | Dictionary | （展開後在裡面再按 `+`） |
| └ `Allows Local Networking` | Boolean | YES |

- 少了第一個，按「從目前位置出發」時 App 會**閃退**
- 少了 App Transport Security，iOS 會擋掉 `http://` 的連線（我們的後端不是 https）
- 如果真機還是連不上，開發期間可以在 App Transport Security 裡再加 `Allows Arbitrary Loads` = YES

---

## 第 5 步：先在模擬器上跑 ⭐ 建議先做這步

1. Xcode 上方中間選一台模擬器，例如 **iPhone 15**
2. 按左上角 **▶**（或 `Cmd + R`）
3. 模擬器打開後會看到地圖與路線；切到「待確認」可以看到需要修正的店家
4. 模擬定位：模擬器選單 **Features → Location → Custom Location**，填 `24.7961`、`120.9967`（清大）

模擬器連的是 `http://127.0.0.1:8000`，不用改任何設定。

**出現紅色錯誤、編譯不過** → 截圖錯誤訊息貼到群組（這些 Swift 檔還沒在 Xcode 編譯過，第一次有錯誤是正常的）

---

## 第 6 步：裝到真的 iPhone

**6-1 登入 Apple ID（只做一次）**
Xcode 選單 → Settings → **Accounts** → 左下 `+` → Apple ID → 登入

**6-2 簽名**
藍色專案圖示 → TARGETS 選 PlaceSaver → **Signing & Capabilities**
- 勾 **Automatically manage signing**
- Team 選 **你的名字 (Personal Team)**
- 出現 Bundle Identifier 錯誤 → 把 Bundle Identifier 改成更獨特的，例如加上 `.test1`

**6-3 iPhone 打開開發者模式（只做一次）**
用線接上 Mac → iPhone 跳出「要信任這部電腦嗎」→ 信任
iPhone 設定 → 隱私權與安全性 → 最下面 **開發者模式** → 打開 → 重新開機

**6-4 讓 App 連到你的 Mac**
- 查 Mac 的 IP：系統設定 → Wi-Fi → 目前連線旁的「詳細資訊」→ **IP 位址**（例如 `192.168.1.23`）
- 打開 `ios/RoutePlanning/APIClient.swift`，找到 `192.168.1.10`，改成你 Mac 的 IP
- iPhone 和 Mac 要**連同一個 Wi-Fi**

> ⚠️ **學校 Wi-Fi 常常會擋裝置之間互連**，手機會連不到 Mac。
> 改用 **iPhone 的個人熱點**：iPhone 開熱點 → Mac 連上去 → 重新查 Mac 的 IP（會變成 `172.20.10.x`）→ 改進 `APIClient.swift`

**6-5 執行**
1. Xcode 上方中間的裝置選單，選**你的 iPhone**
2. 按 **▶**
3. 第一次會說「不受信任的開發者」：iPhone 設定 → 一般 → **VPN 與裝置管理** → 點你的 Apple ID → **信任**
4. 再按一次 ▶，App 就會出現在 iPhone 上
5. App 問「要允許尋找本地網路上的裝置嗎」→ **允許**；問定位 → **使用 App 時允許**

---

## 常見問題

| 狀況 | 原因 / 解法 |
|---|---|
| `Invalid redeclaration` 或 `'main' attribute can only apply to one type` | `RoutePlanningDemoApp.swift` 沒有取消 Target Membership（第 3 步最後） |
| 地圖是空的、出現「伺服器發生錯誤」 | 後端沒開，或 `APIClient.swift` 的 IP 不對，或手機跟 Mac 不在同一個網路 |
| 真機一直連不上，模擬器可以 | 學校 Wi-Fi 擋住 → 改用個人熱點；Mac 防火牆擋住 → 系統設定 → 網路 → 防火牆，允許 Python |
| 按「從目前位置出發」閃退 | 第 4 步的定位權限沒加 |
| 7 天後 App 打不開 | 免費帳號的限制，接上 Mac 再按一次 ▶ 就好 |
| 待確認是空的 | 正常，代表沒有需要修正的店家；可以用第 1 步的 `POST /import` 放一篇「今天心情好～」測試 |

---

## 還沒做的

- **Share Extension**（在 IG／脆按分享 → 存進 App）：程式碼寫好了，還沒在 Xcode 建立和測試，步驟見 [ShareExtension/README.md](ShareExtension/README.md)
- **收藏清單**畫面：目前只有地圖與路線、待確認兩個分頁
