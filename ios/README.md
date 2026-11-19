# ios/ — iPhone App（趙悅廷；在黃子瑄的 Mac 上用 Xcode 測試）

這個資料夾放 Xcode 專案與 App 畫面。需要 iOS 17 以上。

> **想在 iPhone 上看到 App**：照 [RUN_ON_IPHONE.md](RUN_ON_IPHONE.md) 一步一步做。

## 目前的畫面

| 資料夾 | 負責人 | 內容 |
|---|---|---|
| `RoutePlanning/` | 趙悅廷 | 地圖（店家標記、分類篩選）與路線規劃；`APIClient.swift` 是全 App 共用的連線工具 |
| `Correction/` | 趙孔瑞屏 | 更正介面：AI 看不出店名、或地圖查不到的店家，讓使用者修正 / 新增 / 刪除 |
| `App/` | 全組 | App 入口 `Group15App.swift`：把各畫面組成下方分頁 |

**加進 Xcode 專案**：左邊專案列表按右鍵 → **Add Files to "專案名稱"** → 選資料夾。
`Correction/` 會用到 `RoutePlanning/APIClient.swift` 裡的 `API`、`Category`、`Color(hex:)`，兩個要一起加。

`RoutePlanning/RoutePlanningDemoApp.swift` 是單獨測試用的 `@main`，併進主專案時要刪掉（一個 App 只能有一個 `@main`）。

這些 Swift 檔還沒在 Xcode 編譯過，有錯誤訊息請貼到群組。

## 連接後端

後端只要開一個（見 `backend/README.md`），所有畫面都連同一個網址：

- 模擬器：`http://127.0.0.1:8000`（`APIClient.swift` 預設就是這個）
- 實機：改成 Mac 的區網 IP，例如 `http://192.168.x.x:8000`，後端也要用 `--host 0.0.0.0` 啟動
- 用 `http://`（不是 https）時，要在 `Info.plist` 設定允許，否則 iOS 會擋掉連線

## 資料格式

以 `backend/API說明.md` 為準。`APIClient.swift` 用 `.convertFromSnakeCase`，`geo_status` 會自動變成 `geoStatus`。
