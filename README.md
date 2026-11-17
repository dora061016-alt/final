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

## 執行（以下指令 Mac 把 `py` 換成 `python3`）

**1. 啟動後端**（一個終端機，開著不關）
```bash
py -m pip install -r backend/requirements.txt
py -m uvicorn finalproject1:app --reload --app-dir backend
```
打開 http://127.0.0.1:8000/docs 可以在網頁上測試。

**2. 啟動 AI 分類**（另一個終端機）
```bash
py ai/worker.py              # 處理一次所有待判斷的貼文
py ai/worker.py --watch 10   # 每 10 秒自動處理新貼文（Demo 時用這個）
py ai/worker.py --dry-run    # 只看結果，不寫回後端
```

沒有設定 `ANTHROPIC_API_KEY` 時會使用「規則模式」（免費、不呼叫 AI）。
規則模式看得懂美食帳號常見的「🔎店名」「📌店名」「📍地址」「店名：」「地址：」標示，一篇可以抓到多家店。

## 資料流程

所有資料都存在後端的資料庫，API 說明見 [backend/API說明.md](backend/API說明.md)。

```
iPhone 分享 ──POST /import──▶ 後端資料庫（貼文）
                                  │ 後端背景抓 IG 內文
                                  ▼
ai/worker.py ◀─GET /items?pending=true─┘
   │ 找店名、地區、地址、分類（一篇可多家）
   ├─ 找到 ──POST /items/{id}/places──▶ 後端自動查座標
   └─ 找不到 ─PATCH ai_status=failed──▶ 交給使用者在更正畫面輸入
                                  │
App 地圖、路線 ◀──GET /places?has_coords=true
App 更正畫面   ◀──GET /items?needs_input=true
```
