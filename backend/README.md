# backend/ — 後端（負責人：黃子瑄）

這個資料夾放 FastAPI 後端、匯入流程、資料庫相關程式。

## 要放的東西
- FastAPI 主程式（例如 `main.py`）
- 貼文匯入流程（Share Extension 傳來的資料 → 存成原始貼文）
- 資料庫、帳號、路線 API
- `requirements.txt`（後端用到的套件）

## 目前的內容

| 檔案 | 內容 |
|---|---|
| `finalproject1.py` | FastAPI 主程式：接收分享、抓 IG 貼文內文、Google Maps 連結解析、存資料庫（一篇貼文可存多家店）、查座標 |
| `API說明.md` | 每個 API 的用法與資料格式 |
| `requirements.txt` | 後端用到的套件 |

資料庫 `places.db` 會在第一次啟動時自動建立在這個資料夾，不會被上傳。

### 啟動

在專案最外層執行：

| | Windows | Mac |
|---|---|---|
| 安裝套件 | `py -m pip install -r backend/requirements.txt` | `pip3 install -r backend/requirements.txt` |
| 啟動 | `py -m uvicorn finalproject1:app --reload --app-dir backend` | `python3 -m uvicorn finalproject1:app --reload --app-dir backend` |

啟動後打開 http://127.0.0.1:8000/docs 可以在網頁上測試。

> ⚠️ AI 的更正介面 API 預設也用 8000 port，兩個要同時開的話，其中一個加 `--port 8001`。
> 之後會把 AI 分類串進這個後端，到時候只要開一個就好。

## 跟 AI 分類（ai/）怎麼串
AI 分類的程式在 `../ai/`，有兩種接法：

**1. 處理一篇貼文**
```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ai"))

from catogorization import process_post
result = process_post({
    "id": "post_123",
    "url": "https://www.instagram.com/p/...",
    "platform": "instagram",
    "title": "...",
    "caption": "貼文內文",
    "hashtags": ["店名", "台北美食"],
    "location_tag": "IG 地點標籤（沒有就空字串）",
})
# result 的格式見 ../contract/processed_post.schema.json
```

**2. 更正介面的 API**：`../ai/api.py` 裡有一個 `router`，掛上去就有 5 個路由
```python
from api import router as correction_router
app.include_router(correction_router)
```

## 注意
- 金鑰、密碼放在專案最外層的 `.env`，不要寫在程式裡，也不要上傳
- 要改 JSON 格式的話，先改 `../contract/processed_post.schema.json`，並在群組通知大家
