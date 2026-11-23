



# 路線規劃模組

架構：**Python 後端（FastAPI）負責所有邏輯，Swift 只負責畫面。**

```
iPhone App（Swift / SwiftUI + MapKit）     ← RoutePlanning/
   地圖、清單、按鈕
        │  HTTP + JSON
        ▼
路線規劃後端（FastAPI，port 8001）        ← backend/app/
   ├ 店家 / 分類資料：向黃子瑄的後端拿
   │     │  GET /places
   │     ▼
   │  黃子瑄的後端（port 8000）             ← backend/finalproject1.py（資料庫）
   ├ 直線距離 + 排序演算法
   ├ 起終點處理、上限與座標檢查
   └ Google Maps 連結、分段
```

## Python 後端（backend/）

| 檔案 | 內容 |
|---|---|
| `app/config.py` | 設定值：地點上限 8、每個連結的途經點上限 9 |
| `app/domain.py` | 演算法用的資料（純 Python） |
| `app/geo.py` | 直線距離（Haversine）、距離文字 |
| `app/planner.py` | 排序演算法：窮舉 + 剪枝（≤ 9 點）、最近鄰居法 + 2-opt（更多點） |
| `app/google_maps.py` | 產生 Google Maps 連結、自動分段 |
| `app/models.py` | 資料表格式（Category、Place）與 API 的輸入輸出 |
| `app/mock_data.py` | 假資料：13 個新竹地點（1 個故意沒座標），測試用 |
| `app/repository.py` | 讀黃子瑄後端的 `/places`，把 `lat`/`lng`、分類文字轉成路線規劃的格式 |
| `app/search.py` | 搜尋：正規化、相關詞擴展、多欄位加權排序、多店貼文切段 |
| `app/service.py` | 主要流程：檢查請求 → 整理起終點 → 排序 → 整理成 App 要的格式 |
| `app/main.py` | API 入口 |
| `tests/` | 測試 |

### 啟動

**方式一（建議，App 用這個）：只開一個伺服器**

路線規劃已經掛進黃子瑄的 `finalproject1.py`，直接讀資料庫。匯入、修正畫面、路線規劃都在 8000：

```powershell
# 在專案最外層執行
py -m pip install -r backend/requirements.txt
py -m uvicorn finalproject1:app --reload --app-dir backend
```

App 的 `API.baseURL` 用 `http://127.0.0.1:8000`（更正畫面要用 `/items`、`/places`，只有 8000 有）。

**方式二：路線規劃單獨開 8001**（只測路線規劃時用）

要開兩個終端機，兩個後端都要開：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-routing.txt

# 終端機 1：黃子瑄的後端（店家資料庫）
.\.venv\Scripts\python.exe -m uvicorn finalproject1:app --host 127.0.0.1 --port 8000

# 終端機 2：路線規劃
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

（Mac 上把 `.\.venv\Scripts\python.exe` 換成 `.venv/bin/python`）

啟動後打開 http://127.0.0.1:8001/docs ，可以直接在瀏覽器裡試每個 API，不需要 Mac 或 iPhone。

**只想用假資料**（不開黃子瑄的後端）：啟動路線規劃前先設定環境變數
`$env:PLACES_SOURCE = "mock"`（Mac：`export PLACES_SOURCE=mock`）。

黃子瑄的後端沒開時，`/api/places` 會回 503 和「連不到店家資料」的訊息。

### 測試

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### API

| 方法 | 路徑 | 用途 |
|---|---|---|
| GET | `/api/config` | 設定值（地點上限） |
| GET | `/api/categories` | 所有分類 |
| GET | `/api/places` | 店家清單（含顏色、能不能選），可加 `?category_ids=1&category_ids=2` |
| GET | `/api/places/search?q=生魚片` | 搜尋：店名、分類、地址、貼文內文，加上相關詞（`app/search.py` 的 `SYNONYM_GROUPS`），照相關程度排序 |
| POST | `/api/routes/plan` | 規劃路線 |

規劃路線的請求範例：

```json
{
  "start": { "type": "current_location", "latitude": 24.7961, "longitude": 120.9967 },
  "end": { "type": "return_to_start" },
  "place_ids": [6, 8, 4],
  "optimize": true
}
```

- `start.type`：`current_location`（要帶經緯度）或 `place`（要帶 `place_id`）
- `end.type`：`auto`（最後一站就是終點）、`return_to_start`、`place`（要帶 `place_id`）
- `optimize`：`true` 自動排最短順序；`false` 照 `place_ids` 的順序（使用者手動拖曳後）
- 錯誤會回傳 400，`{"detail": "給使用者看的訊息"}`

## Swift 前端（RoutePlanning/）

| 檔案 | 內容 |
|---|---|
| `APIClient.swift` | 連線到後端、資料格式 |
| `RoutePlannerViewModel.swift` | 畫面狀態，呼叫 API |
| `RoutePlannerView.swift` | 畫面一：地圖、分類篩選、選地點、起終點 |
| `RouteResultView.swift` | 畫面二：路線預覽、拖曳排序、開啟 Google Maps |
| `LocationManager.swift` | 取得目前位置 |
| `RoutePlanningDemoApp.swift` | 單獨測試用的 App 入口（併進主專案時要刪掉） |

### 在 Mac 上執行

1. 先在 Mac 上啟動 Python 後端（見上方）
2. Xcode → New Project → iOS App（SwiftUI），最低版本 iOS 17
3. 刪掉自動產生的 `ContentView.swift` 和 `XXXApp.swift`，把這個資料夾的 `.swift` 檔拖進專案
4. Target → Info 新增：
   - `Privacy - Location When In Use Usage Description`：用來規劃從你目前位置出發的路線
   - `App Transport Security Settings` → `Allows Local Networking` = YES（允許連到 http 的本機後端）
5. 模擬器定位：Features → Location → Custom Location，填 `24.7961, 120.9967`（清大）

**用實機測試**：完整步驟見 [ios/RUN_ON_IPHONE.md](../RUN_ON_IPHONE.md)。`APIClient.swift` 會自動判斷：模擬器連 `127.0.0.1:8000`，真機連 `#else` 那行的 IP（改成 Mac 的區網 IP），後端要用 `--host 0.0.0.0` 啟動，手機和 Mac 要在同一個 Wi-Fi。

## 跟其他組員的資料怎麼對應

| 黃子瑄 `/places` | 路線規劃 / App |
|---|---|
| `lat` / `lng` | `latitude` / `longitude` |
| `category`（文字，例如 `"咖啡廳"`） | `category_id`（編號，見 `app/config.py` 的 `CATEGORIES`） |
| `category` 是空的或不在清單裡 | 歸到「其他」 |
| `post_url` | `source_url` |

分類清單與 `ai/catogorization.py` 的 6 個固定分類相同，要改的話兩邊一起改。
沒有座標的店家（`geo_status` 是 `not_found` 或還在查）會顯示，但不能加入路線。
