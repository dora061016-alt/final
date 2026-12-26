"""
Group 15 Final Project - 資料分享匯入與儲存（後端）
接收 iOS Share Extension 分享過來的資料，存進 SQLite，
並提供 API 給 AI 分類（趙孔瑞屏）與路線規劃（趙悅廷）使用。

啟動方式：
    pip3 install --user -r requirements.txt
    python3 -m uvicorn finalproject1:app --reload --host 127.0.0.1 --port 8000
    （只接受本機連線，模擬器測試用這個就好。
      要讓真的 iPhone 或組員連進來才改成 --host 0.0.0.0，
      但目前 API 沒有權限保護，同網路的人都能讀、改、刪資料，用完記得改回來）
測試頁面：
    http://127.0.0.1:8000/docs

API 說明請看 API說明.md
Share Extension（iPhone 端）的 Xcode 專案之後會放在 ../ios/

資料結構：一篇貼文（shared_items）可以有多家店（places）

資料流程：
    1. POST /import 收到連結/文字，存成一篇貼文
       - 一般連結（IG 等）：背景抓網頁標題、內文、縮圖 → page_title / page_description / image_url
       - Google Maps 連結：背景直接解析，建立一家店
    2. AI 讀內文，用 POST /items/{id}/places 把找到的店家（可以多家）寫回來
       看不出店名則用 PATCH /items/{id} 標記 ai_status = failed
    3. 每家店一寫入，後端自動查地址與經緯度 → address / lat / lng
    4. AI 判斷失敗或地圖查不到 → GET /items?needs_input=true 會列出來，
       讓使用者在 App 的修正畫面自己輸入店名

地圖查詢服務：
    有設定環境變數 GOOGLE_MAPS_API_KEY → 用 Google Places API
    沒設定 → 用免費的 OpenStreetMap（Nominatim），小店可能查不到
"""
import html
import json
import math
import os
import re
import sqlite3
import threading
import time
import urllib.parse
import uuid
import urllib.request
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Annotated, List, Literal, Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.config import CATEGORIES as _CATEGORIES   # 全組共用的 6 個固定分類
from app.main import install as install_routing    # 趙悅廷的路線規劃 API
from app.main import use_repository
from app.repository import SQLitePlaceRepository

app = FastAPI(title="Group 15 API（匯入 + 路線規劃）")

# 資料庫檔案放在這支程式旁邊（測試時用環境變數 PLACES_DB 換成暫時的檔案，不會動到真的資料）
DB = Path(os.environ.get("PLACES_DB") or Path(__file__).with_name("places.db"))
# 貼文封面圖存在資料庫旁邊的 photos/ 資料夾（不會上傳到 GitHub）
PHOTO_DIR = DB.with_name("photos")

# 路線規劃（/api/...）直接讀同一個資料庫，只要開這一個伺服器
CATEGORY_NAMES = [c["name"] for c in _CATEGORIES]
use_repository(SQLitePlaceRepository(DB))
install_routing(app)

USER_AGENT = "Group15-PlaceSaver/0.1 (NTHU student project)"  # 誠實表明是程式
GOOGLE_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY")
# 沒有 Google 金鑰時，預設不用免費的 OpenStreetMap（台灣小店幾乎查不到、又要排隊）：
# 直接標成 not_found，交給 iPhone App 用 Apple 地圖找（AutoLocate.swift），找到再存回來。
# 想用 OpenStreetMap（例如沒有 Mac 的組員測試）：啟動前設定環境變數 USE_OSM=1
USE_OSM = os.environ.get("USE_OSM") == "1"


# ======================= 資料庫 =======================

def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # 刪除貼文時，一起刪掉底下的店家
    return conn


# 舊版把店家資訊放在 shared_items（一篇貼文只能一家店），現在搬到 places
LEGACY_PLACE_COLUMNS = (
    "name", "area", "address", "category", "lat", "lng", "place_types", "geo_status",
)


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS shared_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT,
                text TEXT,
                source_app TEXT,
                page_title TEXT,        -- 網頁標題
                page_description TEXT,  -- 網頁簡介，IG 的貼文內文在這裡
                image_url TEXT,         -- 縮圖
                ai_status TEXT,         -- AI 判斷結果：null 還沒判斷 / ok / failed / manual 使用者輸入
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS places (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL REFERENCES shared_items(id) ON DELETE CASCADE,
                name TEXT,
                area TEXT,         -- 區域線索，例如「中山區」
                address TEXT,
                category TEXT,
                lat REAL,          -- 緯度
                lng REAL,          -- 經度
                place_types TEXT,  -- Google 回傳的地點類型（JSON 陣列）
                geo_status TEXT,   -- 查座標結果：null 查詢中 / ok / approx 大概位置（只到巷弄或路段）/ not_found / from_link / manual
                opening_hours TEXT,  -- 營業時間（AI 從貼文抓的，例如「11:30–21:00｜週一公休」；使用者可修改）
                notes TEXT,          -- 使用者自己的筆記，例如「這家很好吃」
                created_at TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_places_item ON places(item_id)")
        # 收藏的路線：資料夾（例如「宜蘭遊」）＋路線名稱（例如「Day1」），整條路線存成 JSON
        conn.execute("""
            CREATE TABLE IF NOT EXISTS saved_routes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folder TEXT NOT NULL,      -- 路線的類別，例如「宜蘭遊」
                name TEXT NOT NULL,        -- 路線名稱，例如「Day1」
                request TEXT NOT NULL,     -- 規劃時的設定（起點、終點、地點），JSON
                route TEXT NOT NULL,       -- 規劃結果（每一站、距離、Google Maps 連結），JSON
                created_at TEXT
            )
        """)

        # 舊的資料庫沒有 opening_hours 欄位 → 補上（原本的資料不會動）
        place_cols = {r["name"] for r in conn.execute("PRAGMA table_info(places)")}
        if "opening_hours" not in place_cols:
            conn.execute("ALTER TABLE places ADD COLUMN opening_hours TEXT")
        if "notes" not in place_cols:
            conn.execute("ALTER TABLE places ADD COLUMN notes TEXT")

        # 舊的資料庫：把店家欄位搬到 places，再從 shared_items 移除
        existing = {r["name"] for r in conn.execute("PRAGMA table_info(shared_items)")}
        legacy = [c for c in LEGACY_PLACE_COLUMNS if c in existing]
        if legacy:
            if "name" in legacy:
                cols = ", ".join(legacy)
                conn.execute(
                    f"INSERT INTO places (item_id, {cols}, created_at) "
                    f"SELECT id, {cols}, created_at FROM shared_items WHERE name IS NOT NULL"
                )
            for col in legacy:
                conn.execute(f"ALTER TABLE shared_items DROP COLUMN {col}")


init_db()


def update_row(item_id: int, **fields):
    """更新一篇貼文"""
    if not fields:
        return
    sets = ", ".join(f"{k} = ?" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE shared_items SET {sets} WHERE id = ?", (*fields.values(), item_id))


def update_place(place_id: int, **fields):
    """更新一家店"""
    if not fields:
        return
    sets = ", ".join(f"{k} = ?" for k in fields)
    with get_conn() as conn:
        conn.execute(f"UPDATE places SET {sets} WHERE id = ?", (*fields.values(), place_id))


def insert_place(conn, item_id: int, **fields) -> int:
    fields["item_id"] = item_id
    fields["created_at"] = datetime.now().isoformat(timespec="seconds")
    cols = ", ".join(fields)
    marks = ", ".join("?" for _ in fields)
    return conn.execute(
        f"INSERT INTO places ({cols}) VALUES ({marks})", tuple(fields.values())
    ).lastrowid


def get_place(place_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM places WHERE id = ?", (place_id,)).fetchone()
    return dict(row) if row else None


def get_row(item_id: int) -> Optional[dict]:
    """拿一篇貼文，連同底下的店家（places）"""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM shared_items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return None
        places = conn.execute(
            "SELECT * FROM places WHERE item_id = ? ORDER BY id", (item_id,)
        ).fetchall()
    return {**dict(row), "places": [dict(p) for p in places]}


# ======================= 網址處理 =======================

# 這些是追蹤用的參數，拿掉才不會把同一個連結當成不同的
TRACKING_PARAMS = {"igsh", "igshid", "g_st", "si", "fbclid", "ref", "share_id"}


def clean_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    parts = urllib.parse.urlsplit(url.strip())
    if parts.netloc.lower().endswith("instagram.com"):
        # IG 貼文網址只靠路徑就能開；? 後面全是追蹤碼（igsh、evlk…，IG 常換名字），全部去掉
        query = []
    else:
        query = [
            (k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
            if k not in TRACKING_PARAMS and not k.startswith("utm_")
        ]
    return urllib.parse.urlunsplit(
        (parts.scheme, parts.netloc, parts.path.rstrip("/"), urllib.parse.urlencode(query), "")
    )


def open_url(url: str, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=timeout)


# ======================= 一般連結：抓網頁資訊 =======================

def fetch_preview(url: str) -> dict:
    """讀網頁 <head> 裡的 og:title / og:description / og:image。抓不到就回傳空的"""
    try:
        with open_url(url) as resp:
            page = resp.read(2_000_000).decode("utf-8", errors="ignore")
    except Exception:
        return {}

    def meta(prop):
        m = re.search(
            rf'<meta[^>]+(?:property|name)="{prop}"[^>]+content="([^"]*)"', page
        ) or re.search(
            rf'<meta[^>]+content="([^"]*)"[^>]+(?:property|name)="{prop}"', page
        )
        return html.unescape(m.group(1)).strip() if m else None

    title = meta("og:title")
    if not title:
        m = re.search(r"<title[^>]*>([^<]*)", page)
        title = html.unescape(m.group(1)).strip() if m else None
    return {
        "page_title": title,
        "page_description": meta("og:description") or meta("description"),
        "image_url": meta("og:image"),
    }


def save_preview(item_id: int, url: str):
    """背景執行：抓完網頁資訊再寫回資料庫，iPhone 不用等"""
    info = fetch_preview(url)
    if any(info.values()):
        update_row(item_id, **info)
    if is_instagram(url):
        # 先用沒有播放鍵的大圖，抓不到才用預覽圖（reels 的預覽圖中間有播放鍵）
        save_photo(item_id, instagram_media_url(url)) or save_photo(item_id, info.get("image_url"))


# ======================= 貼文封面圖 =======================

MAX_PHOTO_BYTES = 3_000_000
_photo_failed: set = set()   # 這次啟動已經下載失敗過的貼文，不要一直重試


def is_instagram(url: Optional[str]) -> bool:
    return bool(url) and urllib.parse.urlsplit(url).netloc.lower().endswith("instagram.com")


def instagram_media_url(url: Optional[str]) -> Optional[str]:
    """
    IG 貼文的原始封面圖網址（沒有 reels 預覽圖上的播放鍵，也比較大張）：
    https://www.instagram.com/reel/ABC/ → https://www.instagram.com/p/ABC/media/?size=l
    這不是 IG 公開文件寫的用法，哪天失效就會改用預覽圖（og:image）。
    """
    if not is_instagram(url):
        return None
    m = re.search(r"/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", urllib.parse.urlsplit(url).path)
    return f"https://www.instagram.com/p/{m.group(1)}/media/?size=l" if m else None


def photo_path(item_id: int) -> Path:
    return PHOTO_DIR / f"{item_id}.jpg"


def save_photo(item_id: int, image_url: Optional[str]) -> bool:
    """
    下載貼文封面圖存起來。IG 的圖片網址幾天後就會失效，所以存檔當下就要下載。
    只收 IG：Threads 的預覽圖通常是作者大頭貼，不是店家照片（App 會顯示空白）。
    """
    if not image_url or not image_url.startswith("https://"):
        return False
    try:
        with open_url(image_url, timeout=8) as resp:
            if not resp.headers.get_content_type().startswith("image/"):
                return False
            data = resp.read(MAX_PHOTO_BYTES + 1)
    except Exception:
        return False
    if not data or len(data) > MAX_PHOTO_BYTES:
        return False
    PHOTO_DIR.mkdir(exist_ok=True)
    photo_path(item_id).write_bytes(data)
    return True


def ensure_photo(item_id: int) -> bool:
    """還沒下載過照片（例如舊資料）：先用存的網址下載，網址過期就重新抓一次貼文拿新的網址"""
    if photo_path(item_id).exists():
        return True
    if item_id in _photo_failed:
        return False
    item = get_row(item_id)
    ok = False
    if item and is_instagram(item["url"]):
        ok = save_photo(item_id, instagram_media_url(item["url"])) or save_photo(item_id, item["image_url"])
        if not ok:
            fresh = fetch_preview(item["url"]).get("image_url")
            if fresh:
                update_row(item_id, image_url=fresh)
                ok = save_photo(item_id, fresh)
    if not ok:
        _photo_failed.add(item_id)
    return ok


# ======================= Google Maps 連結 =======================

def is_google_maps(url: Optional[str]) -> bool:
    if not url:
        return False
    parts = urllib.parse.urlsplit(url)
    host, path = parts.netloc.lower(), parts.path
    if host == "maps.app.goo.gl" or (host == "goo.gl" and path.startswith("/maps")):
        return True
    return "google." in host and (host.startswith("maps.") or path.startswith("/maps"))


def parse_google_maps_url(url: str) -> dict:
    """從完整的 Google Maps 網址取出店名和經緯度"""
    result = {"name": None, "lat": None, "lng": None}
    decoded = urllib.parse.unquote(url)

    # 座標：!3d緯度!4d經度 是地標本身的位置，最準；@緯度,經度 是地圖畫面中心
    m = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", decoded) or \
        re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", decoded)
    if m:
        result["lat"], result["lng"] = float(m.group(1)), float(m.group(2))

    # 店名：/maps/place/店名/...
    m = re.search(r"/maps/place/([^/@]+)", url)
    if m:
        result["name"] = urllib.parse.unquote_plus(m.group(1)).strip()

    # ?q=... 或 ?query=...：可能是座標，也可能是店名
    qs = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    q = (qs.get("q") or qs.get("query") or [None])[0]
    if q:
        cm = re.fullmatch(r"\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)\s*", q)
        if cm and result["lat"] is None:
            result["lat"], result["lng"] = float(cm.group(1)), float(cm.group(2))
        elif not cm and not result["name"]:
            result["name"] = q.strip()
    return result


def expand_url(url: str) -> str:
    """把 maps.app.goo.gl 這種短網址展開成完整網址"""
    try:
        with open_url(url) as resp:
            return resp.geturl()
    except Exception:
        return url


def name_from_share_text(text: Optional[str]) -> Optional[str]:
    """Google Maps 分享的文字通常是「店名\\n網址」，取第一行不是網址的字"""
    for line in (text or "").splitlines():
        line = line.strip()
        if line and not line.startswith("http"):
            return line
    return None


def handle_google_maps(item_id: int, url: str, text: Optional[str]):
    """背景執行：解析 Google Maps 連結，建立一家店（店名已知，不需要 AI 判斷）"""
    full = expand_url(url) if "goo.gl" in url else url
    info = parse_google_maps_url(full)
    name = info["name"] or name_from_share_text(text)

    update_row(item_id, source_app="google_maps")
    if not name:  # 連結裡沒有店名，交給 AI 或使用者判斷
        return

    fields = {"name": name}
    if info["lat"] is not None:
        fields.update(lat=info["lat"], lng=info["lng"], geo_status="from_link")
    with get_conn() as conn:
        place_id = insert_place(conn, item_id, **fields)
    update_row(item_id, ai_status="ok")

    # 有店名但連結裡沒座標 → 用店名去查
    if info["lat"] is None:
        geocode_place(place_id)


# ======================= 查地址與經緯度 =======================

def geocode_google(query: str) -> Optional[dict]:
    """Google Places API (New) Text Search"""
    body = json.dumps({"textQuery": query, "languageCode": "zh-TW", "regionCode": "TW"}).encode()
    req = urllib.request.Request(
        "https://places.googleapis.com/v1/places:searchText",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": GOOGLE_API_KEY,
            "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.location,places.types",
        },
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        places = json.load(resp).get("places") or []
    if not places:
        return None
    p = places[0]
    return {
        "matched_name": (p.get("displayName") or {}).get("text"),
        "address": p.get("formattedAddress"),
        "lat": p["location"]["latitude"],
        "lng": p["location"]["longitude"],
        "place_types": json.dumps(p.get("types", []), ensure_ascii=False),
    }


# OpenStreetMap 的規定：每秒最多查 1 次
_osm_lock = threading.Lock()
_osm_last = 0.0


def geocode_osm(query: str) -> Optional[dict]:
    """OpenStreetMap Nominatim（免費，小店可能查不到）"""
    global _osm_last
    params = urllib.parse.urlencode({
        "q": query, "format": "jsonv2", "limit": 1,
        "countrycodes": "tw", "accept-language": "zh-TW",
    })
    with _osm_lock:
        wait = 1.0 - (time.time() - _osm_last)
        if wait > 0:
            time.sleep(wait)
        try:
            with open_url(f"https://nominatim.openstreetmap.org/search?{params}") as resp:
                results = json.load(resp)
        finally:
            _osm_last = time.time()
    if not results:
        return None
    r = results[0]
    return {
        "matched_name": r.get("name"),
        "address": r.get("display_name"),
        "lat": float(r["lat"]),
        "lng": float(r["lon"]),
    }


def geocode(query: str) -> Optional[dict]:
    try:
        return geocode_google(query) if GOOGLE_API_KEY else geocode_osm(query)
    except Exception:
        return None


def _normalize(s: str) -> str:
    return re.sub(r"[\s\W_]+", "", s or "").lower()


def name_matches(wanted: str, found: Optional[str]) -> bool:
    """查到的地點名稱要跟店名對得上（地圖查不到時常會回傳「差不多」但錯的地方）"""
    a, b = _normalize(wanted), _normalize(found)
    if not a or not b:
        return False
    return a in b or b in a or SequenceMatcher(None, a, b).ratio() >= 0.6


CITY_RE = re.compile(r"([一-鿿]{2})[市縣]")


def expected_city(row: dict) -> Optional[str]:
    """從地址或區域找出城市（例如「新竹」），用來檢查查到的地點在不在同一個城市"""
    m = CITY_RE.search(f'{row["address"] or ""} {row["area"] or ""}')
    return m.group(1).replace("臺", "台") if m else None


def in_city(city: Optional[str], found_address: Optional[str]) -> bool:
    """同名的地方很多（例如東門城：新竹、台南都有），城市不對就不要"""
    if not city:
        return True
    return city in (found_address or "").replace("臺", "台")


def geocode_place(place_id: int):
    """背景執行：用地址或店名（＋區域）查座標，寫回資料庫"""
    row = get_place(place_id)
    if not row or not (row["name"] or row["address"]):
        return
    if not GOOGLE_API_KEY and not USE_OSM:
        update_place(place_id, geo_status="not_found")  # 交給 App 用 Apple 地圖找
        return
    city = expected_city(row)

    # 查詢順序：地址 → 店名＋區域 → 只用店名
    # (查詢字串, 是否要檢查名稱對得上)
    queries = []
    if row["address"]:
        queries.append((row["address"], False))
    if row["name"]:
        if row["area"]:
            queries.append((f'{row["name"]} {row["area"]}', True))
        queries.append((row["name"], True))

    # 最後手段：OpenStreetMap 幾乎沒有台灣的門牌，完整地址常常查不到。
    # 把地址縮短到巷弄、路段再查，找到的是「大概的位置」（geo_status = approx），
    # 會出現在修正畫面讓使用者確認。
    if row["address"]:
        queries += [(q, False, "approx") for q in approx_address_queries(row["address"])]

    for q, check_name, *status in queries:
        result = geocode(q)
        if not result:
            continue
        if check_name and not name_matches(row["name"], result["matched_name"]):
            continue
        if not in_city(city, result["address"]):
            continue
        result.pop("matched_name")
        if row["address"]:  # 已經有地址（AI 從內文抄的）就保留，只補座標
            result.pop("address")
        update_place(place_id, geo_status=status[0] if status else "ok", **result)
        return
    update_place(place_id, geo_status="not_found")


ROAD_RE = re.compile(r"路|街|大道|段|巷")


def approx_address_queries(address: str, limit: int = 4) -> list:
    """
    把地址縮短成查得到的樣子，由精準到粗略：
        台北市大安區忠孝東路四段170巷6弄20號3樓
        → 台北市大安區忠孝東路四段170巷6弄 → 台北市忠孝東路四段170巷6弄
        → 台北市大安區忠孝東路四段170巷   → …… → 台北市忠孝東路四段
    （OSM 的行政區界線常跟地址不一樣，所以每一層都再試一次「不帶區」的版本）
    """
    a = re.sub(r"\s+", "", address)
    a = re.sub(r"[（(].*$", "", a)                                   # 括號後面的補充說明
    a = re.sub(r"\d+(?:[-之]\d+)?號.*$|\d+(?:[-之]\d+)?$", "", a)    # 門牌（含 11-3號、11之3號）和後面的樓層
    levels = [a]
    for pattern in (r"\d+弄$", r"\d+巷$"):
        if re.search(pattern, levels[-1]):
            levels.append(re.sub(pattern, "", levels[-1]))
    out = []
    for level in levels:
        no_district = re.sub(r"([市縣])[一-鿿]{1,3}[區鄉鎮市]", r"\1", level)
        for q in (level, no_district):
            if q and q not in out and q != address and ROAD_RE.search(q):
                out.append(q)
    return out[:limit] if len(out) <= limit else out[:limit - 1] + [out[-1]]  # 一定留最粗的「路段」


# ======================= API =======================

class SharedItem(BaseModel):
    url: Optional[str] = None
    text: Optional[str] = None
    source_app: Optional[str] = None


NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def check_category(value: Optional[str]) -> Optional[str]:
    """分類只能是 6 個固定分類之一（見 app/config.py）"""
    if value is not None and value not in CATEGORY_NAMES:
        raise ValueError(f"分類只能是：{'、'.join(CATEGORY_NAMES)}")
    return value


class PlaceIn(BaseModel):
    name: NonEmpty
    area: Optional[str] = None
    address: Optional[str] = None
    category: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    opening_hours: Optional[str] = None   # 營業時間，例如「11:30–21:00｜週一公休」

    _check_category = field_validator("category")(check_category)


class PlacesCreate(BaseModel):
    places: List[PlaceIn] = Field(min_length=1)
    # AI 判斷出來傳 ok；使用者在修正畫面自己輸入傳 manual
    ai_status: Literal["ok", "manual"] = "ok"


class ItemUpdate(BaseModel):
    ai_status: Literal["ok", "failed", "manual"]


class PlaceUpdate(BaseModel):
    name: Optional[NonEmpty] = None
    area: Optional[str] = None
    address: Optional[str] = None
    category: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    opening_hours: Optional[str] = None   # 營業時間，例如「11:30–21:00｜週一公休」
    notes: Optional[str] = Field(default=None, max_length=2000)   # 使用者自己的筆記；送空字串＝清掉

    _check_category = field_validator("category")(check_category)


IG_CODE = re.compile(r"/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)")


def ig_code(url: Optional[str]) -> Optional[str]:
    """IG 同一篇貼文可能是 /p/、/reel/、/reels/、/tv/，有沒有 www 都一樣 → 用代碼比"""
    if not url or "instagram.com" not in urllib.parse.urlsplit(url).netloc.lower():
        return None
    m = IG_CODE.search(urllib.parse.urlsplit(url).path)
    return m.group(1) if m else None


def find_same_post(conn, url: Optional[str]):
    """找之前存過的同一篇貼文（先比完整網址，IG 再比貼文代碼）"""
    if not url:
        return None
    row = conn.execute("SELECT id, ai_status FROM shared_items WHERE url = ?", (url,)).fetchone()
    if row:
        return row
    code = ig_code(url)
    if not code:
        return None
    for row in conn.execute(
        "SELECT id, url, ai_status FROM shared_items WHERE url LIKE ? ORDER BY id",
        (f"%instagram.com%{code}%",),
    ):
        if ig_code(row["url"]) == code:
            return row
    return None


@app.post("/import")
def import_item(item: SharedItem, background: BackgroundTasks):
    """Share Extension 用 URLSession POST 到這裡"""
    if not item.url and not item.text:
        raise HTTPException(400, "url 和 text 至少要有一個")

    url = clean_url(item.url)
    with get_conn() as conn:
        old = find_same_post(conn, url)
        if old:
            item_id = old["id"]
            has_places = conn.execute(
                "SELECT 1 FROM places WHERE item_id = ? LIMIT 1", (item_id,)
            ).fetchone()
            # 有店家、或還在處理中（AI 還沒跑完 / 在「待確認」等使用者）→ 就是存過了
            if has_places or old["ai_status"] in (None, "failed"):
                return {"id": item_id, "status": "already_saved"}
            # 之前存過，但底下的店家都被刪光了 → 當成重新分享：清掉 AI 結果，整篇重跑
            conn.execute(
                "UPDATE shared_items SET ai_status = NULL, text = COALESCE(?, text), "
                "source_app = COALESCE(?, source_app) WHERE id = ?",
                (item.text, item.source_app, item_id),
            )
        else:
            cur = conn.execute(
                "INSERT INTO shared_items (url, text, source_app, created_at) VALUES (?, ?, ?, ?)",
                (url, item.text, item.source_app, datetime.now().isoformat(timespec="seconds")),
            )
            item_id = cur.lastrowid

    if is_google_maps(url):
        background.add_task(handle_google_maps, item_id, url, item.text)
    elif url:
        background.add_task(save_preview, item_id, url)
    return {"id": item_id, "status": "saved"}


@app.get("/items")
def list_items(pending: bool = False, needs_input: bool = False):
    """
    列出貼文（新的在前），每篇都帶著底下的店家 places
    - pending=true：AI 還沒判斷過的（給 AI 分類用）
    - needs_input=true：AI 判斷失敗、或有店家地圖查不到的（給修正畫面讓使用者輸入）
    """
    sql = "SELECT * FROM shared_items"
    if pending:
        sql += " WHERE ai_status IS NULL"
    elif needs_input:
        sql += (
            " WHERE ai_status = 'failed'"
            " OR id IN (SELECT item_id FROM places WHERE geo_status IN ('not_found', 'approx'))"
        )
    with get_conn() as conn:
        rows = conn.execute(sql + " ORDER BY id DESC").fetchall()
        all_places = conn.execute("SELECT * FROM places ORDER BY id").fetchall()

    by_item = {}
    for p in all_places:
        by_item.setdefault(p["item_id"], []).append(dict(p))
    return [{**dict(r), "places": by_item.get(r["id"], [])} for r in rows]


@app.get("/items/{item_id}")
def get_item(item_id: int):
    row = get_row(item_id)
    if not row:
        raise HTTPException(404, "找不到這筆資料")
    return row


@app.patch("/items/{item_id}")
def update_item(item_id: int, update: ItemUpdate):
    """標記 AI 判斷結果，例如看不出店名時傳 ai_status = failed"""
    if not get_row(item_id):
        raise HTTPException(404, "找不到這筆資料")
    update_row(item_id, ai_status=update.ai_status)
    return get_row(item_id)


@app.post("/items/{item_id}/places")
def add_places(item_id: int, body: PlacesCreate, background: BackgroundTasks):
    """把一篇貼文裡找到的店家寫回來（可以多家）。同一篇裡同名的店不會重複新增"""
    item = get_row(item_id)
    if not item:
        raise HTTPException(404, "找不到這筆資料")

    seen = {_normalize(p["name"]) for p in item["places"]}
    to_geocode = []
    with get_conn() as conn:
        for place in body.places:
            key = _normalize(place.name)
            if key in seen:
                continue
            seen.add(key)
            fields = place.model_dump(exclude_none=True)
            if place.lat is not None and place.lng is not None:
                fields["geo_status"] = "manual"
                insert_place(conn, item_id, **fields)
            else:
                fields.pop("lat", None)
                fields.pop("lng", None)
                to_geocode.append(insert_place(conn, item_id, **fields))

    update_row(item_id, ai_status=body.ai_status)
    for place_id in to_geocode:
        background.add_task(geocode_place, place_id)
    return get_row(item_id)


class MapPlaceIn(BaseModel):
    """從地圖直接收藏的一家店（例如連鎖店的其他分店）：名稱、地址、座標都來自 Apple 地圖"""
    name: NonEmpty
    address: Optional[str] = None
    area: Optional[str] = None
    category: Optional[str] = None
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)

    _check_category = field_validator("category")(check_category)


# 名字開頭常見的地名（跟 App 的 Branches.placeWords 一樣）
_PLACE_WORDS = {"台北", "臺北", "新北", "桃園", "新竹", "竹北", "苗栗", "台中", "臺中",
                "彰化", "台南", "臺南", "高雄", "基隆", "宜蘭", "花蓮", "台東", "臺東"}


def _brand_core(name: str) -> str:
    """
    品牌名的第一個詞，用來判斷是不是同一個品牌：
    「飴棠 黑糖·豆花·仙草·鮮奶凍-光復店」→「飴棠」、「小小麥巨城店」→「小小麥」
    """
    words = [w for w in re.split(r"[\s·・\-–—|｜/（）()]+", (name or "").strip()) if w]
    if len(words) > 1 and words[0] in _PLACE_WORDS:   # 「新竹 鄭記肉圓」的品牌是「鄭記肉圓」
        words = words[1:]
    first = words[0] if words else ""
    # 去掉最後的「XX店」：分店名通常 2～4 個字，從短的開始試，品牌至少留 2 個字
    for n in (2, 3, 4):
        if first.endswith("店") and len(first) - n - 1 >= 2 and \
                re.fullmatch(r"[\u4e00-\u9fff]+", first[-(n + 1):-1]):
            first = first[:-(n + 1)]
            break
    return _normalize(first)


def _meters_between(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """兩點的大約距離（公尺），判斷是不是同一家店用"""
    dy = (lat1 - lat2) * 110_540
    dx = (lng1 - lng2) * 111_320 * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot(dx, dy)


@app.post("/places")
def save_place_from_map(body: MapPlaceIn):
    """
    不用經過 IG 貼文，直接收藏一家店（App 的「找其他分店」用）。
    會建一筆「從地圖收藏」的資料（不用 AI 判斷），座標直接用地圖給的。
    同一個品牌（名字寫法不同也算，例如「飴棠」和「飴棠 黑糖…-光復店」）、
    而且距離 150 公尺內的店已經收藏過，就不重複新增。
    """
    key = _brand_core(body.name)
    with get_conn() as conn:
        for row in conn.execute("SELECT * FROM places WHERE lat IS NOT NULL"):
            if _brand_core(row["name"]) == key and \
                    _meters_between(row["lat"], row["lng"], body.lat, body.lng) < 150:
                return {"status": "already_saved", "place": dict(row)}
        cur = conn.execute(
            "INSERT INTO shared_items (text, source_app, ai_status, created_at) VALUES (?, ?, ?, ?)",
            (f"從地圖收藏：{body.name}", "apple_maps", "manual", datetime.now().isoformat(timespec="seconds")),
        )
        fields = body.model_dump(exclude_none=True)
        place_id = insert_place(conn, cur.lastrowid, geo_status="manual", **fields)
    return {"status": "saved", "place": get_place(place_id)}


@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    """刪除一篇貼文，底下的店家也會一起刪除"""
    with get_conn() as conn:
        place_ids = [r["id"] for r in conn.execute("SELECT id FROM places WHERE item_id = ?", (item_id,))]
        cur = conn.execute("DELETE FROM shared_items WHERE id = ?", (item_id,))
    if cur.rowcount == 0:
        raise HTTPException(404, "找不到這筆資料")
    photo_path(item_id).unlink(missing_ok=True)   # 照片也一起刪
    _remove_journal_photos(place_ids)
    return {"status": "deleted"}


@app.get("/places")
def list_places(has_coords: bool = False, category: Optional[str] = None):
    """
    列出所有店家（新的在前），附上來源貼文的網址與縮圖（給地圖、路線規劃用）
    - has_coords=true：只列出已經有經緯度的
    - category=咖啡廳：只列出某個分類
    """
    sql = (
        "SELECT p.*, s.url AS post_url, s.image_url AS post_image_url "
        "FROM places p JOIN shared_items s ON s.id = p.item_id WHERE 1 = 1"
    )
    params = []
    if has_coords:
        sql += " AND p.lat IS NOT NULL AND p.lng IS NOT NULL"
    if category:
        sql += " AND p.category = ?"
        params.append(category)
    with get_conn() as conn:
        rows = conn.execute(sql + " ORDER BY p.id DESC", params).fetchall()
    return [dict(r) for r in rows]


@app.get("/places/{place_id}")
def read_place(place_id: int):
    row = get_place(place_id)
    if not row:
        raise HTTPException(404, "找不到這家店")
    return row


# ---------- 旅遊紀錄的照片（使用者自己上傳） ----------
# 存在 photos/journal/{店家 id}/{照片 id}.jpg，不用資料庫：資料夾裡有哪些檔案就是哪些照片。
# App 直接把 JPEG 檔放在 body 送來（Content-Type: image/jpeg），不用另外裝上傳檔案的套件。

JOURNAL_DIR = PHOTO_DIR / "journal"
JOURNAL_MAX_BYTES = 10 * 1024 * 1024   # 一張最多 10 MB（App 會先縮小，通常不到 1 MB）
JOURNAL_MAX_PHOTOS = 8                 # 一家店最多 8 張
_PHOTO_ID = re.compile(r"^[0-9a-f]{32}$")


def journal_dir(place_id: int) -> Path:
    return JOURNAL_DIR / str(place_id)


def journal_photo_path(place_id: int, photo_id: str) -> Path:
    if not _PHOTO_ID.match(photo_id):       # 只接受自己產生的 id，避免 ../ 之類的路徑
        raise HTTPException(404, "找不到這張照片")
    return journal_dir(place_id) / f"{photo_id}.jpg"


def _require_place(place_id: int) -> None:
    if not get_place(place_id):
        raise HTTPException(404, "找不到這家店")


@app.get("/places/{place_id}/journal-photos")
def list_journal_photos(place_id: int):
    """這家店的旅遊紀錄照片，舊的在前"""
    _require_place(place_id)
    folder = journal_dir(place_id)
    files = sorted(folder.glob("*.jpg"), key=lambda f: f.stat().st_mtime) if folder.exists() else []
    return [
        {"id": f.stem, "created_at": datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec="seconds")}
        for f in files if _PHOTO_ID.match(f.stem)
    ]


@app.post("/places/{place_id}/journal-photos", status_code=201)
async def upload_journal_photo(place_id: int, request: Request):
    """上傳一張照片（body 是 JPEG 檔本身）"""
    _require_place(place_id)
    data = await request.body()
    if not data:
        raise HTTPException(400, "沒有收到照片")
    if len(data) > JOURNAL_MAX_BYTES:
        raise HTTPException(413, "照片太大了（最多 10 MB）")
    if not data.startswith(b"\xff\xd8"):    # JPEG 檔開頭一定是 FF D8
        raise HTTPException(415, "只接受 JPEG 照片")
    folder = journal_dir(place_id)
    folder.mkdir(parents=True, exist_ok=True)
    if len(list(folder.glob("*.jpg"))) >= JOURNAL_MAX_PHOTOS:
        raise HTTPException(409, f"一家店最多 {JOURNAL_MAX_PHOTOS} 張照片")
    photo_id = uuid.uuid4().hex
    (folder / f"{photo_id}.jpg").write_bytes(data)
    return {"id": photo_id}


@app.get("/places/{place_id}/journal-photos/{photo_id}")
def read_journal_photo(place_id: int, photo_id: str):
    path = journal_photo_path(place_id, photo_id)
    if not path.exists():
        raise HTTPException(404, "找不到這張照片")
    # 照片 id 不會重複使用，可以放心讓手機暫存
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "max-age=31536000"})


@app.delete("/places/{place_id}/journal-photos/{photo_id}")
def delete_journal_photo(place_id: int, photo_id: str):
    path = journal_photo_path(place_id, photo_id)
    if not path.exists():
        raise HTTPException(404, "找不到這張照片")
    path.unlink()
    return {"status": "deleted"}


def _remove_journal_photos(place_ids) -> None:
    """店家刪掉時，旅遊紀錄的照片也一起刪"""
    for place_id in place_ids:
        folder = journal_dir(place_id)
        if folder.exists():
            for f in folder.glob("*"):
                f.unlink(missing_ok=True)
            folder.rmdir()


@app.get("/places/{place_id}/photo")
def place_photo(place_id: int, own_only: bool = False):
    """
    這家店的封面圖：
    1. 所屬貼文的封面（IG 才有）
    2. 沒有的話，用使用者自己上傳的第一張旅遊紀錄照片
    own_only=true：只看自己上傳的（合輯貼文好幾家共用一張封面，App 不用那張）
    都沒有 → 404，App 顯示空白
    """
    row = get_place(place_id)
    if not row:
        raise HTTPException(404, "找不到這家店")
    if not own_only and ensure_photo(row["item_id"]):
        return FileResponse(photo_path(row["item_id"]), media_type="image/jpeg",
                            headers={"Cache-Control": "max-age=86400"})
    folder = journal_dir(place_id)
    files = sorted((f for f in folder.glob("*.jpg") if _PHOTO_ID.match(f.stem)),
                   key=lambda f: f.stat().st_mtime) if folder.exists() else []
    if files:
        # 自己的照片可能會刪掉或換 → 不讓手機暫存
        return FileResponse(files[0], media_type="image/jpeg", headers={"Cache-Control": "no-cache"})
    raise HTTPException(404, "這篇貼文沒有照片")


@app.patch("/places/{place_id}")
def patch_place(place_id: int, update: PlaceUpdate, background: BackgroundTasks):
    """只更新有傳進來的欄位。店名/區域/地址有變、又沒直接給座標 → 自動重查座標"""
    row = get_place(place_id)
    if not row:
        raise HTTPException(404, "找不到這家店")
    fields = update.model_dump(exclude_none=True)
    if not fields:
        raise HTTPException(400, "沒有要更新的欄位")

    gave_coords = "lat" in fields or "lng" in fields
    place_changed = any(
        k in fields and fields[k] != row[k] for k in ("name", "area", "address")
    )

    if gave_coords:
        fields["geo_status"] = "manual"
    elif place_changed:
        # 店名改了但沒給新地址 → 舊地址、舊座標可能是別家店的，先清掉
        if "address" not in fields:
            fields["address"] = None
        fields.update(lat=None, lng=None, place_types=None, geo_status=None)
        background.add_task(geocode_place, place_id)

    update_place(place_id, **fields)
    return get_place(place_id)


@app.post("/places/{place_id}/geocode")
def regeocode(place_id: int, background: BackgroundTasks):
    """手動要求重查座標（例如之前查不到）"""
    if not get_place(place_id):
        raise HTTPException(404, "找不到這家店")
    background.add_task(geocode_place, place_id)
    return {"status": "queued"}


@app.delete("/places/{place_id}")
def delete_place(place_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM places WHERE id = ?", (place_id,))
    if cur.rowcount == 0:
        raise HTTPException(404, "找不到這家店")
    _remove_journal_photos([place_id])
    return {"status": "deleted"}


# ---------- 收藏的路線 ----------

ShortName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]


class SavedRouteIn(BaseModel):
    folder: ShortName          # 類別，例如「宜蘭遊」；沒有這個類別就等於新增
    name: ShortName            # 路線名稱，例如「Day1」
    request: dict              # App 規劃時送出的設定（PlanRequest）
    route: dict                # 規劃結果（PlannedRoute），打開收藏時直接顯示，不用重算


class SavedRouteUpdate(BaseModel):
    folder: Optional[ShortName] = None
    name: Optional[ShortName] = None
    request: Optional[dict] = None   # 「取代」收藏：換成改過的路線
    route: Optional[dict] = None


def saved_route_row(row) -> dict:
    return {
        "id": row["id"], "folder": row["folder"], "name": row["name"],
        "request": json.loads(row["request"]), "route": json.loads(row["route"]),
        "created_at": row["created_at"],
    }


@app.get("/routes")
def list_routes(folder: Optional[str] = None):
    """收藏的路線（新的在前）；folder=宜蘭遊 只列這個類別"""
    sql, args = "SELECT * FROM saved_routes", ()
    if folder:
        sql, args = sql + " WHERE folder = ?", (folder,)
    with get_conn() as conn:
        rows = conn.execute(sql + " ORDER BY id DESC", args).fetchall()
    return [saved_route_row(r) for r in rows]


@app.get("/routes/folders")
def list_route_folders():
    """所有類別和裡面有幾條路線（最近用過的類別在前），收藏時讓使用者選"""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT folder, COUNT(*) AS count, MAX(id) AS last FROM saved_routes "
            "GROUP BY folder ORDER BY last DESC"
        ).fetchall()
    return [{"folder": r["folder"], "count": r["count"]} for r in rows]


class FolderRename(BaseModel):
    old: ShortName
    new: ShortName


@app.post("/routes/folders/rename")
def rename_route_folder(body: FolderRename):
    """
    類別改名：這個類別裡的路線全部一起改。
    新名稱跟另一個類別一樣的話，兩個類別會合併成一個。
    """
    with get_conn() as conn:
        cur = conn.execute("UPDATE saved_routes SET folder = ? WHERE folder = ?", (body.new, body.old))
    if cur.rowcount == 0:
        raise HTTPException(404, "找不到這個類別")
    return {"folder": body.new, "count": cur.rowcount}


class FolderDelete(BaseModel):
    folder: ShortName


@app.post("/routes/folders/delete")
def delete_route_folder(body: FolderDelete):
    """刪除整個類別：裡面的路線一起刪（收藏的地點不受影響）"""
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM saved_routes WHERE folder = ?", (body.folder,))
    if cur.rowcount == 0:
        raise HTTPException(404, "找不到這個類別")
    return {"status": "deleted", "count": cur.rowcount}


@app.post("/routes")
def save_route(body: SavedRouteIn):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO saved_routes (folder, name, request, route, created_at) VALUES (?, ?, ?, ?, ?)",
            (body.folder, body.name, json.dumps(body.request, ensure_ascii=False),
             json.dumps(body.route, ensure_ascii=False), datetime.now().isoformat(timespec="seconds")),
        )
        row = conn.execute("SELECT * FROM saved_routes WHERE id = ?", (cur.lastrowid,)).fetchone()
    return saved_route_row(row)


@app.patch("/routes/{route_id}")
def update_route(route_id: int, update: SavedRouteUpdate):
    """改路線名稱、移到別的類別，或用改過的路線取代（request + route）"""
    fields = update.model_dump(exclude_none=True)
    if not fields:
        raise HTTPException(400, "沒有要更新的欄位")
    for key in ("request", "route"):
        if key in fields:
            fields[key] = json.dumps(fields[key], ensure_ascii=False)
    sets = ", ".join(f"{k} = ?" for k in fields)
    with get_conn() as conn:
        cur = conn.execute(f"UPDATE saved_routes SET {sets} WHERE id = ?", (*fields.values(), route_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "找不到這條路線")
        row = conn.execute("SELECT * FROM saved_routes WHERE id = ?", (route_id,)).fetchone()
    return saved_route_row(row)


@app.delete("/routes/{route_id}")
def delete_route(route_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM saved_routes WHERE id = ?", (route_id,))
    if cur.rowcount == 0:
        raise HTTPException(404, "找不到這條路線")
    return {"status": "deleted"}


# ---------- 測試用（不會存進資料庫） ----------

@app.get("/preview")
def preview(url: str):
    """看某個連結能抓到什麼網頁資訊"""
    return fetch_preview(url)


@app.get("/geocode")
def geocode_test(q: str):
    """看某個店名/地址能查到什麼座標"""
    return {"service": "google" if GOOGLE_API_KEY else "openstreetmap", "result": geocode(q)}
