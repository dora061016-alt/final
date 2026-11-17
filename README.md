# Group 15 — 社群貼文景點收藏 App

從社群媒體收藏景點 → AI 自動分類 → 在地圖上查看 → 規劃路線。

## 資料夾分工

```
final/
├── ai/          AI 分類、更正介面          趙孔瑞屏
├── backend/     FastAPI 後端、匯入流程      黃子瑄
├── ios/         iPhone App（Xcode 專案）   趙悅廷
└── contract/    共用 JSON 格式（大家都要遵守）
```

> 第一次用 GitHub？看 [HOW_TO_UPLOAD.md](HOW_TO_UPLOAD.md)

**規則**
- 只改自己的資料夾；要動別人的，先在群組講
- 要改 JSON 格式，先改 `contract/processed_post.schema.json` 並通知大家
- 金鑰、密碼放在最外層的 `.env`（不會被上傳），範本見 `.env.example`
- 每次開始寫之前先 **Pull**，寫完 **Commit → Push**

## 第一次設定

**1. 下載專案**：VS Code 按 `Ctrl/Cmd + Shift + P` → `Git: Clone` → 貼上專案網址

**2. 安裝 Python 套件**（在專案最外層執行）

| | Windows | Mac |
|---|---|---|
| 安裝套件 | `py -m pip install -r ai/requirements.txt` | `pip3 install -r ai/requirements.txt` |

## 執行 AI 分類（以下指令 Mac 把 `py` 換成 `python3`）

```bash
py ai/catogorization.py            # 處理 ai/data/raw/posts/ 裡的新貼文
py ai/catogorization.py --force    # 全部重新處理
py ai/check_contract.py            # 檢查輸出格式有沒有符合 contract
py -m uvicorn api:app --reload --app-dir ai    # 啟動更正介面 API
```

啟動 API 後打開 http://127.0.0.1:8000/docs 可以在網頁上測試。

沒有設定 `ANTHROPIC_API_KEY` 時會自動使用「規則模式」（免費、不呼叫 AI，但準確度較低）。

## 資料流程

```
ai/data/raw/posts/*.json          原始貼文（處理前，不會被修改）
        │  AI / 規則擷取店名、分類 → OpenStreetMap 查座標
        ▼
ai/data/processed/places/*.json   處理結果（App 讀這個）
        │  使用者在更正介面確認 / 修改
        ▼
ai/data/processed/places/*.json   同一個檔案更新，並保留修改紀錄
```
