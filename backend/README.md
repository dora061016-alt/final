# backend/ — 後端（負責人：黃子瑄）

這個資料夾放 FastAPI 後端、匯入流程、資料庫相關程式。

## 要放的東西
- FastAPI 主程式（例如 `main.py`）
- 貼文匯入流程（Share Extension 傳來的資料 → 存成原始貼文）
- 資料庫、帳號、路線 API
- `requirements.txt`（後端用到的套件）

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
