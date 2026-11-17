# ios/ — iPhone App（負責人：趙悅廷，在黃子瑄的 Mac 上測試）

這個資料夾放 Xcode 專案。

## 要放的東西
- 整個 Xcode 專案資料夾（含 `.xcodeproj`）
- Share Extension

## 已經寫好、可以直接加進 Xcode 專案的檔案
| 檔案 | 內容 |
|---|---|
| `SavedPlacesMapView.swift` | 地圖：用 MapKit 顯示收藏的地點，標記顏色照分類 |
| `PlaceCorrectionView.swift` | 更正介面：確認 / 修改 / 刪除 AI 抓到的地點 |

加入方式：在 Xcode 左邊的專案列表按右鍵 → **Add Files to "專案名稱"** → 選這兩個檔案。
兩個檔案都有 `#Preview`，打開就能在右邊看到畫面。需要 iOS 17 以上。

這兩個檔案還沒在 Xcode 編譯過，有錯誤訊息請貼到群組。

## 連接後端
- 模擬器：後端在同一台 Mac 上執行時，網址用 `http://127.0.0.1:8000`（`PlaceCorrectionView.swift` 預設就是這個）
- 實機：要改成 Mac 的區網 IP，例如 `http://192.168.x.x:8000`
- 用 `http://`（不是 https）時，要在 `Info.plist` 設定允許，否則 iOS 會擋掉連線

## JSON 格式
App 收到的資料格式見 `../contract/processed_post.schema.json`。
用 `JSONDecoder` 的 `.convertFromSnakeCase` 就能把 `post_id` 自動轉成 `postId`。
