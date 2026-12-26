# Group 15 後端 API 說明

所有資料都存在後端的資料庫（`places.db`）。大家都透過下面的 API 讀寫，不要直接改資料庫檔案。

- 網址：`http://<後端電腦的 IP>:8000`
- 互動測試頁面：`http://<IP>:8000/docs`，可以直接在網頁上試每個 API
- 目前後端只接受同一台電腦的連線，要從別台電腦連進來，請先跟負責後端的人說

---

## 資料分成兩層：貼文和店家

**一篇貼文可以有好幾家店**，例如一篇「基隆美食」介紹了兩間咖啡廳，就是 1 篇貼文＋2 家店。

### 貼文（item）

```json
{
  "id": 3,
  "url": "https://www.instagram.com/reel/xxxx",
  "text": "分享時附帶的文字",
  "source_app": "instagram",
  "page_title": "網頁標題",
  "page_description": "IG 的貼文內文在這裡",
  "image_url": "縮圖網址",
  "ai_status": "ok",
  "created_at": "2026-11-09T16:33:00",
  "places": [ { "一家店": "…" }, { "另一家店": "…" } ]
}
```

| 欄位 | 誰填 | 說明 |
|---|---|---|
| `url` `text` `source_app` | iPhone 分享時 | 原始資料 |
| `page_title` `page_description` `image_url` | 後端自動 | 從連結抓的網頁資訊，**給 AI 判斷店名用** |
| `ai_status` | **AI 分類**／修正畫面 | `null` AI 還沒判斷／`ok` 判斷成功／`failed` 判斷失敗，要讓使用者輸入／`manual` 使用者自己輸入的 |

### 店家（place）

```json
{
  "id": 1,
  "item_id": 3,
  "name": "安樓咖啡",
  "area": "基隆仁愛區",
  "category": "咖啡廳",
  "address": "基隆市仁愛區玉田里仁三路11-3號",
  "lat": 25.13,
  "lng": 121.74,
  "place_types": null,
  "geo_status": "ok",
  "created_at": "2026-11-09T16:40:00"
}
```

| 欄位 | 誰填 | 說明 |
|---|---|---|
| `name` `area` `category` | **AI 分類** | 店名、區域線索（如「中山區」）、分類 |

**`category` 只能是這 6 個**（定義在 `app/config.py`），其他的會回傳 422 錯誤：
`餐廳`、`咖啡廳`、`拍照景點`、`戶外自然`、`逛街購物`、`其他`

| `address` | AI 或後端 | 內文有寫就由 AI 傳；沒傳的話後端會自動查 |
| `lat` `lng` | 後端自動 | 店家一寫入就自動查，不用自己查 |
| `geo_status` | 後端自動 | `null` 查詢中／`ok` 查到了／`approx` 只找到大概位置（巷弄或路段，要讓使用者確認）／`not_found` 查不到／`from_link` 從 Google Maps 連結取得／`manual` 手動給的 |
| `opening_hours` | AI 或使用者 | 營業時間，AI 從貼文抓（例如 `11:30–21:00｜週一公休`）；貼文沒寫就是 `null`，不會猜。只代表貼文寫的時間，可能過期 |

---

## 給 AI 分類（趙孔瑞屏）

**1. 拿 AI 還沒判斷的貼文**

```
GET /items?pending=true
```

把每篇的 `text`、`page_title`、`page_description` 給 AI 判斷。美食帳號常在內文最後寫「🔎店名」「📌店名」「📍地址」。**一篇可能有多家店，請讓 AI 全部找出來。**

**2. 判斷成功：把找到的店家全部寫回來**

```
POST /items/{id}/places
Content-Type: application/json

{
  "ai_status": "ok",
  "places": [
    { "name": "習慣這家 Cafe", "area": "基隆中正區", "address": "基隆市中正區義二路53號3樓", "category": "咖啡廳" },
    { "name": "安樓咖啡", "area": "基隆仁愛區", "address": "基隆市仁愛區玉田里仁三路11-3號", "category": "咖啡廳" }
  ]
}
```

- `name` 必填，其他沒有就不用傳
- **不用查座標**，後端收到後會自動查（需要幾秒，所以回傳時 `lat` 可能還是 `null`）
- 內文有地址的話請一起傳，查座標會準很多
- `area` 很重要：同名的店可能很多家，加上區域才查得準
- 同一篇貼文裡同名的店不會重複新增

**3. 判斷失敗（看不出店名）**

```
PATCH /items/{id}
{ "ai_status": "failed" }
```

成功或失敗都要回報，不然這篇會一直留在 `pending` 清單裡。

---

## 修正畫面：讓使用者自己輸入（趙孔瑞屏）

AI 判斷失敗、或有店家地圖查不到的貼文，用這個拿：

```
GET /items?needs_input=true
```

判斷哪一種情況：`ai_status` 是 `failed` 代表要新增店家；否則看 `places` 裡 `geo_status` 是 `not_found`（查不到）或 `approx`（大概位置）的店家，讓使用者修改或確認。
使用者確認大概位置時，用 `PATCH /places/{id}` 送 `lat`、`lng`，`geo_status` 會變成 `manual`。

**新增店家**（AI 判斷失敗時）：

```
POST /items/{id}/places
{ "ai_status": "manual", "places": [ { "name": "使用者輸入的店名", "area": "使用者選的地區" } ] }
```

**修改店家**（查不到、或使用者想改名字/分類）：

```
PATCH /places/{place_id}
{ "name": "新店名", "area": "新地區" }
```

店名、區域或地址有改時，後端會清掉舊座標並自動重查。只改 `category` 不會重查。

**刪除店家**：`DELETE /places/{place_id}`

---

## 給路線規劃（趙悅廷）

路線規劃的 API 已經掛在同一個伺服器上（程式在 `app/`），讀的是同一個資料庫，
欄位由 `app/repository.py` 轉成路線規劃用的格式：

```
GET  /api/config                 設定值（地點上限等）
GET  /api/categories             6 個分類（含 id、顏色）
GET  /api/places                 店家清單：latitude / longitude / category_id / color / selectable
GET  /api/places/search?q=生魚片   搜尋：店名、分類、地址、貼文內文＋相關詞，照相關程度排序，多 score / match_reason
POST /api/routes/plan            規劃路線，回傳順序與 Google Maps 連結
```

| `/places` | → `/api/places` |
|---|---|
| `lat`、`lng` | `latitude`、`longitude` |
| `category`（`"咖啡廳"`） | `category_id`（`2`）、`category_name`、`color` |
| `post_url` | `source_url` |
| 沒有座標 | `selectable: false`、`note: "尚無座標，無法加入路線"` |

---

## 收藏的路線（App「路線規劃」分頁）

路線規劃好之後可以收藏：取一個名稱（例如「Day1」），放進一個類別（例如「宜蘭遊」）。

```
GET    /routes/folders            所有類別和裡面有幾條路線：[{"folder": "宜蘭遊", "count": 2}]
GET    /routes?folder=宜蘭遊       某個類別的路線（新的在前）；不加 folder 就是全部
POST   /routes                    收藏：{"folder": "宜蘭遊", "name": "Day1", "request": {...}, "route": {...}}
PATCH  /routes/{id}               改名稱或換類別：{"name": "第一天", "folder": "宜蘭三天兩夜"}
DELETE /routes/{id}               取消收藏
```

- `request` 是規劃時送給 `/api/routes/plan` 的內容，`route` 是它回傳的結果；打開收藏時直接顯示 `route`，不用重算。
- 類別不用先建立：收藏時填一個新的類別名稱就等於新增。名稱和類別最多 30 個字。

---

## 全部 API

| 方法 | 路徑 | 用途 |
|---|---|---|
| POST | `/import` | iPhone 分享進來（同一個連結不會重複存） |
| GET | `/items` | 列出貼文（含店家）；`?pending=true` AI 還沒判斷的；`?needs_input=true` 要讓使用者輸入的 |
| GET | `/items/{id}` | 單篇貼文（含店家） |
| PATCH | `/items/{id}` | 更新 `ai_status` |
| POST | `/items/{id}/places` | 新增這篇貼文的店家（可多家） |
| DELETE | `/items/{id}` | 刪除貼文，底下的店家也會一起刪除 |
| GET | `/places` | 列出店家；`?has_coords=true`、`?category=...` |
| GET | `/places/{id}` | 單一店家 |
| PATCH | `/places/{id}` | 更新 `name` `area` `address` `category` `lat` `lng` `opening_hours` |
| POST | `/places/{id}/geocode` | 要求重查座標 |
| DELETE | `/places/{id}` | 刪除店家 |
| GET | `/places/{id}/journal-photos` | 旅遊紀錄的照片清單（`id`、`created_at`，舊的在前） |
| POST | `/places/{id}/journal-photos` | 上傳一張照片：body 直接放 JPEG 檔（`Content-Type: image/jpeg`），每張最多 10 MB、一家店最多 8 張 |
| GET | `/places/{id}/journal-photos/{photo_id}` | 讀一張照片（JPEG） |
| DELETE | `/places/{id}/journal-photos/{photo_id}` | 刪一張照片（刪店家時照片也會一起刪） |
| GET | `/preview?url=...` | 測試：看連結能抓到什麼網頁資訊 |
| GET | `/geocode?q=...` | 測試：看某個店名查得到什麼座標 |
| GET | `/api/config` | 路線規劃：設定值 |
| GET | `/api/categories` | 路線規劃：6 個分類（含顏色） |
| GET | `/api/places` | 路線規劃：店家清單（轉換後的格式） |
| GET | `/api/places/search?q=` | 搜尋店家（貼文內文、相關詞，例如 生魚片 → 刺身、漁港），欄位同上，多 `score`、`match_reason`。有 Gemini 金鑰（`GEMINI_API_KEY` 或 backend/.env）時，關鍵字找不到但意思相近的店會接在後面，`match_reason` 是「意思相近」 |
| POST | `/api/routes/plan` | 路線規劃：排出順序、產生 Google Maps 連結 |

---

## 目前的限制

- **查座標改由 iPhone App 用 Apple 地圖找**（免費、台灣小店的資料比較完整）：後端沒有 Google 金鑰時，新店家會直接標成 `not_found`，App 打開或重新整理時用 Apple 地圖找，門牌號碼或店名對得上才用 `PATCH /places/{id}` 存回座標（`geo_status` 變成 `manual`）。找不到的才留在「待確認」。
  - 沒有 Mac／iPhone 的人測試後端時，可以改回用免費的 OpenStreetMap：啟動前設定環境變數 `USE_OSM=1`（Windows：`$env:USE_OSM = "1"`）。**OSM 幾乎沒有台灣的門牌資料**，完整地址通常查不到；查詢順序是：完整地址 → 店名＋地區 → 只用店名 → 地址縮短到巷弄／路段（這一步得到的是 `approx` 大概位置）。
  - 有 Google Places 金鑰（`.env` 的 `GOOGLE_MAPS_API_KEY`）時，後端會直接用 Google 查，API 用法都不變。
- 同一篇貼文的店家都被刪光後再分享一次，會整篇重新處理（重新抓內文、AI 判斷）；還有店家的話只回「之前已經存過了」。
- 兩篇貼文介紹同一家店時，目前會存成兩家店。
- 查座標時會檢查城市：貼文寫「新竹市」，查到台南的同名地點會被丟掉（例如東門城新竹、台南都有）。
- 還沒有帳號系統，所有人的資料混在一起。
- 還沒有權限控管，知道網址的人都能讀、改、刪資料。
