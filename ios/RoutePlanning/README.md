



# 路線規劃模組

架構：**Python 後端（FastAPI）負責所有邏輯，Swift 只負責畫面。**

```
iPhone App（Swift / SwiftUI + MapKit）     ← RoutePlanning/
   地圖、清單、按鈕
        │  HTTP + JSON
        ▼
Python 後端（FastAPI）                    ← backend/
   ├ 店家 / 分類資料（目前是假資料）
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
| `app/mock_data.py` | 假資料：5 個分類、13 個新竹地點（1 個故意沒座標） |
| `app/repository.py` | 讀取資料的介面，之後換成真資料 |
| `app/service.py` | 主要流程：檢查請求 → 整理起終點 → 排序 → 整理成 App 要的格式 |
| `app/main.py` | API 入口 |
| `tests/` | 測試 |

### 啟動

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

（Mac 上把 `.\.venv\Scripts\python.exe` 換成 `.venv/bin/python`）

啟動後打開 http://127.0.0.1:8000/docs ，可以直接在瀏覽器裡試每個 API，不需要 Mac 或 iPhone。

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

**用實機測試**：把 `APIClient.swift` 的 `API.baseURL` 改成執行後端那台電腦的區網 IP（例如 `http://192.168.1.10:8000`），手機和電腦要在同一個 Wi-Fi。如果連不上，開發期間可以暫時把 `Allows Arbitrary Loads` 設成 YES。

## 給組員：怎麼換成真資料

在 Python 寫一個有這兩個方法的類別，然後在 `app/main.py` 換掉 `MockPlaceRepository()`：

```python
class DatabasePlaceRepository:
    def get_categories(self) -> list[Category]: ...
    def get_places(self) -> list[Place]: ...

_service = RouteService(DatabasePlaceRepository())
```

路線規劃只需要店家的 `id`、`name`、`category_id`、`latitude`、`longitude`。
沒有座標的店家會顯示，但不能加入路線。
