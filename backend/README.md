# backend/ — 後端（黃子瑄：匯入與儲存；趙悅廷：路線規劃）

**只要開一個伺服器**：匯入、店家資料、路線規劃都在同一個 8000 port。

## 目前的內容

| 檔案 | 負責人 | 內容 |
|---|---|---|
| `finalproject1.py` | 黃子瑄 | **主程式**：接收分享、抓 IG 貼文內文、Google Maps 連結解析、存資料庫（一篇貼文可存多家店）、查座標。啟動時會把路線規劃的 API 一起掛上來 |
| `API說明.md` | 黃子瑄 | 每個 API 的用法與資料格式（**全組的資料格式以這份為準**） |
| `app/` | 趙悅廷 | 路線規劃：排序演算法、Google Maps 連結（`/api/...`） |
| `app/config.py` | 全組 | **6 個固定分類與顏色**（`CATEGORIES`）、路線規劃設定，要改先在群組講 |
| `app/repository.py` | 趙悅廷 | 讀店家資料：`SQLitePlaceRepository` 讀 `places.db`（正式），`MockPlaceRepository` 用假資料（測試） |
| `tests/` | 趙悅廷 | 路線規劃的測試 |
| `requirements.txt` | | 後端用到的套件 |

資料庫 `places.db` 會在第一次啟動時自動建立在這個資料夾，不會被上傳。

## 啟動

在專案最外層執行：

| | Windows | Mac |
|---|---|---|
| 安裝套件 | `py -m pip install -r backend/requirements.txt` | `pip3 install -r backend/requirements.txt` |
| 啟動 | `py -m uvicorn finalproject1:app --reload --app-dir backend` | `python3 -m uvicorn finalproject1:app --reload --app-dir backend` |

啟動後打開 http://127.0.0.1:8000/docs 可以在網頁上測試全部的 API。

AI 分類要另外開一個終端機執行 `py ai/worker.py --watch 10`，它會自動處理新分享進來的貼文。

## 跑路線規劃的測試

在 `backend/` 資料夾執行（用假資料，不會動到 `places.db`）：
```
py -m pytest          （Mac：python3 -m pytest）
```

## 資料格式：兩種 API 讀的是同一份資料

| 意思 | `/places`（匯入、修正畫面用） | `/api/places`（路線規劃用） |
|---|---|---|
| 經緯度 | `lat`、`lng` | `latitude`、`longitude` |
| 分類 | `category: "咖啡廳"` | `category_id: 2`、`category_name`、`color` |
| 來源貼文 | `post_url` | `source_url` |

`/api/places` 的欄位是 `app/repository.py` 從資料庫轉換出來的，資料庫只有一份。

## 注意
- 金鑰、密碼放在專案最外層的 `.env`，不要寫在程式裡，也不要上傳
- 分類只接受 `app/config.py` 裡的 6 個，其他的會回傳 422 錯誤
- 平常用 `--host 127.0.0.1`（預設）。改成 `0.0.0.0` 的話同網路的人都能讀、改、刪資料，用完記得改回來
