"""
MVP 02 - AI-Assisted Categorization
====================================

流程(處理前 / 處理後資料分開存放):

    data/raw/posts/*.json        <- 黃子瑄 匯入的原始貼文(本程式只讀、不修改)
            │
            ▼  1. Claude 讀標題 / 內文 / hashtag / 地點標籤
            │     → 結構化 JSON:店名、分店、地區、分類(固定清單)、標籤、信心分數、依據
            ▼  2. 用店名 + 地址線索查 Google Places 取得「真實」座標
            │     (座標不讓 AI 猜,AI 只負責找店名;座標交給地圖 API)
            ▼  3. 交叉比對(店名相似度、行政區是否吻合)→ 決定是否需要人工確認
            │
    data/processed/places/*.json <- 處理完成的結果(給 App / 資料庫用)
    data/failed/*.json           <- 呼叫失敗的貼文(下次執行會自動重試)

使用方式:
    (在專案最外層 final/ 執行;Mac 把 py 換成 python3)
    py ai/catogorization.py                 # 處理 ai/data/raw/posts 裡所有還沒處理過的貼文
    py ai/catogorization.py --force         # 全部重新處理
    py ai/catogorization.py --file xxx.json # 只處理一篇
    py ai/catogorization.py --mock          # 強制用「規則模式」(不呼叫 AI、免費)

規則模式(假資料模式):
    沒有設定 ANTHROPIC_API_KEY 時會自動使用。不呼叫 AI,改用地點標籤 / hashtag /
    關鍵字來猜店名與分類,輸出格式和 AI 模式完全一樣,方便組員先串接 App 與後端。
    準確度比 AI 差,之後填入金鑰就會自動切換回 AI。

給 FastAPI 後端呼叫:
    from catogorization import process_post
    result = process_post(post_dict)

環境變數:
    ANTHROPIC_API_KEY     (必要)
    GOOGLE_MAPS_API_KEY   (建議;沒有的話改用 OpenStreetMap Nominatim,精準度較差)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import unicodedata
import sys
import time
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Literal

import anthropic
import requests
from pydantic import BaseModel, ValidationError

try:  # 可選:讀取專案最外層的 .env
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass

# ---------------------------------------------------------------------------
# 設定
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw" / "posts"          # 處理前
PROCESSED_DIR = BASE_DIR / "data" / "processed" / "places"  # 處理後
FAILED_DIR = BASE_DIR / "data" / "failed"              # 失敗

MODEL = "claude-opus-5-5"

# 固定分類清單 —— AI 只能從這裡選(對應 App 畫面上的分類按鈕)
# ⚠️ 必須跟 backend/app/config.py 一樣,後端只接受那 6 個
CATEGORIES = ["咖啡廳", "餐廳", "拍照景點", "逛街購物", "戶外自然", "其他"]

# 低於這個分數就標記「需要使用者確認」,交給更正介面
REVIEW_THRESHOLD = 0.7

# ---------------------------------------------------------------------------
# 1. AI 擷取:Prompt + JSON Schema
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = f"""你是一個「社群貼文地點擷取器」,服務對象是想收藏景點的台灣大學生。
你會收到一篇 Instagram / Threads / Facebook 等社群貼文的標題、內文、hashtag,以及(可能有的)貼文地點標籤。
你的任務是找出貼文中「實際介紹、可以去的店家或景點」,並分類。

規則:
1. 只擷取貼文真的在介紹的店家/景點。不要擷取順帶一提的品牌、作者帳號、連鎖品牌總稱(除非貼文明確指某間分店)。
2. 店名用貼文中出現的正式名稱(保留原文,如「好滴咖啡 Drip Cafe」),不要自己翻譯或創造。
   hashtag 常常就是店名(例:#好滴咖啡),地點標籤是最可靠的線索。
3. 分店(例:「信義店」「中山店」)放 branch;沒有就填空字串。
4. 地址:如果貼文有寫完整或部分地址,原文複製到 address_hint;沒有就填空字串。絕對不要猜地址。
5. city / district 只填貼文或地址有明確依據的(例:「台北市」「信義區」);沒依據就填空字串。
6. category 只能從這個清單選一個:{"、".join(CATEGORIES)}。
   - 以咖啡、甜點、下午茶為主 → 咖啡廳
   - 正餐、小吃、酒吧 → 餐廳
   - 以拍照打卡為主要目的(牆面、裝置藝術、夜景點)→ 拍照景點
   - 商店、市集、選物店、百貨 → 逛街購物
   - 步道、公園、海邊、山 → 戶外自然
   - 都不符合 → 其他
7. tags:3~5 個簡短中文標籤,描述特色(例:「不限時」「插座」「寵物友善」「早午餐」「夜景」),只用貼文有提到的。
8. confidence(0~1):你對「店名正確且這是一個真實可去的地點」的把握。
   有地點標籤或完整地址 → 0.9 以上;只有 hashtag 或內文提到店名 → 0.6~0.85;只是推測 → 0.5 以下。
9. evidence:從貼文中原文引用一小段支持這個店名的文字(給使用者確認時參考)。
10. 如果貼文完全沒有可擷取的地點(純心情文、廣告),回傳空的 places 陣列。
11. 美食帳號常用「🔎店名」「📌店名」「📍地址」標示,一篇介紹多家店時每家都要列出來。
12. opening_hours:貼文有寫營業時間或公休日就原文整理成一行(例如「11:30–21:00｜週一公休」),沒寫就填空字串。不要猜。
"""

EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "places": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "branch": {"type": "string"},
                    "city": {"type": "string"},
                    "district": {"type": "string"},
                    "address_hint": {"type": "string"},
                    "category": {"type": "string", "enum": CATEGORIES},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "confidence": {"type": "number"},
                    "evidence": {"type": "string"},
                    "opening_hours": {"type": "string"},
                },
                "required": [
                    "name", "branch", "city", "district", "address_hint",
                    "category", "tags", "confidence", "evidence", "opening_hours",
                ],
                "additionalProperties": False,
            },
        }
    },
    "required": ["places"],
    "additionalProperties": False,
}


class ExtractedPlace(BaseModel):
    name: str
    branch: str
    city: str
    district: str
    address_hint: str
    category: Literal["咖啡廳", "餐廳", "拍照景點", "逛街購物", "戶外自然", "其他"]
    tags: list[str]
    confidence: float
    evidence: str
    opening_hours: str = ""     # 從貼文抓的營業時間,例如「11:30–21:00｜週一公休」;沒寫就空字串


class Extraction(BaseModel):
    places: list[ExtractedPlace]


class ExtractionError(Exception):
    pass


_client: anthropic.Anthropic | None = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # 讀 ANTHROPIC_API_KEY
    return _client


def build_post_text(post: dict) -> str:
    """把原始貼文整理成給 AI 讀的文字。欄位名稱盡量寬鬆,配合匯入端的格式。"""
    title = post.get("title") or ""
    caption = post.get("caption") or post.get("text") or post.get("content") or ""
    hashtags = post.get("hashtags") or []
    if isinstance(hashtags, str):
        hashtags = hashtags.split()
    location_tag = post.get("location_tag") or post.get("location") or ""
    platform = post.get("platform") or post.get("source") or ""

    parts = [
        f"平台:{platform}" if platform else "",
        f"地點標籤:{location_tag}" if location_tag else "地點標籤:(無)",
        f"標題:{title}" if title else "",
        f"內文:\n{caption}" if caption else "",
        f"Hashtags:{' '.join('#' + h.lstrip('#') for h in hashtags)}" if hashtags else "",
    ]
    return "\n".join(p for p in parts if p)


def extract_places(post: dict) -> Extraction:
    """呼叫 Claude,回傳結構化的地點清單。"""
    post_text = build_post_text(post)
    if not post_text.strip():
        return Extraction(places=[])

    response = get_client().beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"<post>\n{post_text}\n</post>"}],
        output_config={
            "effort": "medium",
            "format": {"type": "json_schema", "schema": EXTRACTION_SCHEMA},
        },
        # 模型拒答時自動改用其他模型重跑
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )

    if response.stop_reason == "refusal":
        raise ExtractionError(f"模型拒絕處理:{response.stop_details}")
    if response.stop_reason == "max_tokens":
        raise ExtractionError("輸出被截斷(max_tokens)")

    text = next((b.text for b in response.content if b.type == "text"), None)
    if text is None:
        raise ExtractionError("回應中沒有文字內容")
    try:
        return Extraction.model_validate_json(text)
    except ValidationError as e:
        raise ExtractionError(f"JSON 格式不符:{e}") from e


# ---------------------------------------------------------------------------
# 1b. 規則模式:不用 AI、免費(沒有金鑰時使用)
# ---------------------------------------------------------------------------

# 分類關鍵字:出現越多次,越可能是那個分類
CATEGORY_KEYWORDS = {
    "咖啡廳": ["咖啡", "cafe", "café", "coffee", "拿鐵", "手沖", "甜點", "下午茶", "蛋糕", "不限時"],
    "餐廳": ["餐廳", "美食", "好吃", "義大利麵", "拉麵", "火鍋", "鍋物", "燒肉", "和牛", "牛排", "早午餐", "小吃",
            "酒吧", "套餐", "訂位", "菜單", "bistro", "restaurant", "osteria"],
    "拍照景點": ["拍照", "打卡", "網美", "夜景", "裝置藝術", "ig景點", "好拍", "古蹟", "老街", "寺廟", "觀景台"],
    "逛街購物": ["選物", "市集", "商店", "百貨", "購物", "逛街", "古著", "文創"],
    "戶外自然": ["步道", "登山", "爬山", "公園", "海邊", "沙灘", "露營", "瀑布", "森林", "湖"],
}

# 特色標籤:貼文有提到就加上
TAG_KEYWORDS = [
    "不限時", "插座", "寵物友善", "早午餐", "夜景", "甜點", "手沖", "景觀", "平價",
    "約會", "讀書", "宵夜", "親子", "免費", "日出", "夕陽",
]

# 這些 hashtag 是「泛用標籤」,不是店名
GENERIC_HASHTAG_WORDS = [
    "美食", "咖啡廳", "推薦", "打卡", "景點", "探店", "日常", "旅遊", "週末", "必吃",
    "必去", "台北", "新北", "台中", "台南", "高雄", "台灣", "instagood", "food", "travel",
    "期間限定", "限定", "特典", "優惠", "活動", "新品", "開箱", "抽獎", "團購", "業配",
]

ADDRESS_RE = re.compile(
    r"(?:[一-鿿]{2}[市縣])?(?:[一-鿿]{1,3}[區鄉鎮])?"
    r"[一-鿿]{1,6}(?:路|街|大道)(?:[一二三四五六七八九十\d]+段)?"
    r"(?:\d+巷)?(?:\d+弄)?(?:\d+(?:[-之]\d+)?號)?"     # 號:12號、12之1號、33-49號
)
# 只有縣市、行政區(例如「📍新竹市·東區」),不是店名也不是完整地址
AREA_ONLY_RE = re.compile(r"^(?:[一-鿿]{2}[市縣])?\s*[·・,，、/\s]?\s*(?:[一-鿿]{1,3}[區鄉鎮市])?$")
CITY_RE = re.compile(r"([一-鿿]{2}[市縣])")
DISTRICT_RE = re.compile(r"(?:[市縣])?([一-鿿]{1,2}區)")


def _is_generic_hashtag(tag: str) -> bool:
    t = tag.lower()
    return any(w in t for w in GENERIC_HASHTAG_WORDS) or t.endswith(("區", "市", "縣"))


# --- 美食帳號常見的標示方式 -------------------------------------------------
#   🔎店名 / 📌店名 / 店名:xxx      → 一家店的開頭
#   📍地址 / 地址:xxx               → 這家店的地址(📍後面如果不像地址,就當成店名)
_EMOJI = r"[☀-➿\U0001F300-\U0001FAFF️‍]"
NAME_LABEL_RE = re.compile(r"^\s*(?:" + _EMOJI + r"\s*)*(?:店名|店家|餐廳|名稱|店家名稱)\s*[:：|｜]\s*(.+)$")
NAME_EMOJI_RE = re.compile(r"^\s*(?:🔎|🔍|📌|🏷)️?\s*(.+)$")
ADDR_LABEL_RE = re.compile(r"^\s*(?:" + _EMOJI + r"\s*)*(?:地址|位置|地點)\s*[:：|｜]\s*(.+)$")
ADDR_EMOJI_RE = re.compile(r"^\s*(?:📍|🏠|🗺)️?\s*(.+)$")
# 不是店名的標示(營業時間、電話、價格…)
NOT_NAME_RE = re.compile(r"^(?:營業|時間|電話|價格|價位|低消|公休|休息|預約|訂位|IG|ig|FB|官網|菜單|停車|交通|捷運|🕒|⏰|☎|📞|💰|💲)")


def _clean_name(s: str) -> str:
    s = re.sub(r"#\S+", "", s)                    # 去掉 hashtag
    s = re.sub(_EMOJI, " ", s)                    # 去掉 emoji
    s = re.sub(r"https?://\S+", "", s)
    s = s.strip(" \t「」『』【】[]()()|｜:：-—~～,，。.!！")
    return re.sub(r"\s+", " ", s)


def _looks_like_address(s: str) -> bool:
    """有路名,而且(有門牌/段/巷,或開頭就是縣市/行政區,例如「新竹市東區東門街」)"""
    if not ADDRESS_RE.search(s):
        return False
    return bool(re.search(r"\d|段|號|巷|弄", s)) or bool(re.match(r"\s*[一-鿿]{2}[市縣]|\s*[一-鿿]{1,2}區", s))


def _area_from(text: str) -> tuple[str, str]:
    city = CITY_RE.search(text)
    district = DISTRICT_RE.search(text)
    return (city.group(1) if city else "", district.group(1) if district else "")


# 店名本身的線索：店名有「咖啡」幾乎一定是咖啡廳，比內文關鍵字準
NAME_CATEGORY_HINTS = {
    "咖啡廳": ["咖啡", "cafe", "café", "coffee", "甜點", "茶室", "冰室", "bakery", "烘焙"],
    "餐廳": ["餐廳", "食堂", "麵", "鍋", "燒肉", "牛排", "小吃", "俱樂部", "酒館", "bistro", "kitchen",
            "restaurant", "osteria", "trattoria", "飯", "壽司", "居酒屋"],
    "拍照景點": ["古蹟", "老街", "觀景台", "博物館", "美術館", "車站", "城隍廟"],
    "戶外自然": ["步道", "公園", "海邊", "海灘", "沙灘", "瀑布", "森林", "農場", "濕地", "漁港", "國家公園"],
    "逛街購物": ["百貨", "商場", "購物中心", "市集", "選物", "書店", "outlet"],
}


# 只有在店名「結尾」才算的單一字（「十八尖山」是山，「山腳咖啡」不是）
NAME_SUFFIX_HINTS = {
    "拍照景點": ("城", "廟", "寺", "宮", "塔", "橋"),
    "戶外自然": ("山", "海", "湖", "溪", "島", "岬"),
}


def _category_of(text: str, name: str = "") -> str:
    """店名的線索算 3 分，內文關鍵字每出現一次算 1 分。"""
    lower, name_lower = text.lower(), name.lower()
    scores = {cat: sum(lower.count(k.lower()) for k in kws) for cat, kws in CATEGORY_KEYWORDS.items()}
    for cat, kws in NAME_CATEGORY_HINTS.items():
        if any(k in name_lower for k in kws):
            scores[cat] = scores.get(cat, 0) + 3
    bare = name_lower.strip()
    for cat, ends in NAME_SUFFIX_HINTS.items():
        if bare.endswith(ends):
            scores[cat] = scores.get(cat, 0) + 3
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else ""


# ---------------------------------------------------------------------------
# 營業時間:從貼文抓「⏰ 11:30-21:00」「營業時間:…」「週一公休」這類的行
# ---------------------------------------------------------------------------

_DASH = r"\s*(?:-|–|—|~|～|〜|至|到)\s*"
_CLOCK = r"\d{1,2}[:：]\d{2}"
TIME_RANGE_RE = re.compile(_CLOCK + _DASH + r"(?:" + _CLOCK + r"|翌日\s*" + _CLOCK + r")")
HOURS_LABEL_RE = re.compile(
    r"^\s*(?:" + _EMOJI + r"\s*)*(?:營業時間|營業|時間|開放時間|open(?:ing)?\s*hours?|hours?)\s*[:：|｜]?\s*",
    re.I)
HOURS_EMOJI_RE = re.compile(r"^\s*(?:⏰|🕐|🕑|🕒|🕓|🕔|🕕|🕖|🕗|🕘|🕙|🕚|🕛|⌚|⏱)️?\s*")
_WEEKDAY = r"(?:週|周|星期|禮拜)[一二三四五六日天](?:\s*(?:、|,|，|/|及|和|-|~|～|至|到)\s*(?:週|周|星期|禮拜)?[一二三四五六日天])*"
CLOSED_RE = re.compile(
    r"(?:每?" + _WEEKDAY + r"\s*(?:公休|店休|休息|定休|休)|(?:公休|店休|休息日|定休日?)\s*[:：|｜]?\s*(?:每?" + _WEEKDAY + r"|不定休?)|不定休|全年無休|無公休|24\s*小時營業?)")
ALL_DAY_RE = re.compile(r"24\s*(?:小時|hr|h)", re.I)


def _clean_hours(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = HOURS_EMOJI_RE.sub("", text)
    text = HOURS_LABEL_RE.sub("", text)
    text = re.sub(_EMOJI, "", text)
    text = re.sub(r"\s*(?:-|–|—|~|～|〜)\s*", "–", text)       # 各種破折號、波浪號統一成 –
    text = re.sub(r"\s+", " ", text).strip(" ,，、|｜:：")
    return text


def extract_opening_hours(text: str) -> str:
    """從一段貼文(或一家店的段落)抓營業時間,整理成一行;沒寫就回傳空字串。

    1. 有「營業時間 / ⏰ / 🕒」標記的行
    2. 沒有標記、但有「11:30-21:00」這種時間範圍的行
    3. 公休:「週一公休」「公休:週二、三」「不定休」「全年無休」
    """
    hours: list[str] = []
    closed: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        nf = unicodedata.normalize("NFKC", line)
        labelled = bool(HOURS_EMOJI_RE.match(nf) or HOURS_LABEL_RE.match(nf))
        has_range = bool(TIME_RANGE_RE.search(nf))
        closed_match = CLOSED_RE.search(nf)

        if (labelled and (has_range or ALL_DAY_RE.search(nf))) or has_range:
            cleaned = _clean_hours(line)
            # 公休寫在同一行(「11:00–20:00 週一公休」)也一起保留,不另外重複
            if cleaned and cleaned not in hours:
                hours.append(cleaned)
            continue
        if closed_match:
            value = _clean_hours(closed_match.group(0))
            if value and value not in closed and not any(value in h for h in hours):
                closed.append(value)

    result = "｜".join(hours + closed)
    return result[:100]


def _extract_marked_places(caption: str) -> list[dict]:
    """依 🔎📌📍 / 店名: / 地址: 標示,把一篇貼文切成好幾家店。"""
    places: list[dict] = []
    current: dict | None = None

    def start(name: str, line: str) -> None:
        nonlocal current
        name = _clean_name(name)
        if not name or len(name) > 40 or NOT_NAME_RE.match(name):
            return
        current = {"name": name, "address": "", "lines": [line]}
        places.append(current)

    for line in caption.splitlines():
        if not line.strip():
            continue
        m = NAME_LABEL_RE.match(line) or NAME_EMOJI_RE.match(line)
        if m and not _looks_like_address(m.group(1)):
            start(m.group(1), line)
            continue
        m = ADDR_LABEL_RE.match(line) or ADDR_EMOJI_RE.match(line)
        if m:
            value = m.group(1).strip()
            if _looks_like_address(value):
                addr = ADDRESS_RE.search(value)
                prefix = _clean_name(value[: addr.start()])
                if prefix and (current is None or current["address"]):
                    # 「📍好滴咖啡 台北市信義區…」:同一行有店名和地址
                    start(prefix, line)
                if current is not None and not current["address"]:
                    current["address"] = value[addr.start():].strip()
                    current["lines"].append(line)
            elif AREA_ONLY_RE.match(value.strip()):
                pass  # 「📍新竹市·東區」:只是地區,不當店名(地區之後由整篇貼文判斷)
            elif current is None or current["address"]:
                start(value, line)  # 「📍好滴咖啡」:📍 後面是店名
            continue
        if current is not None:
            current["lines"].append(line)
    return places


def extract_places_rules(post: dict) -> Extraction:
    """
    不呼叫 AI,用規則找地點。
    1. 先找 🔎📌📍 / 店名: / 地址: 標示 → 可以抓到多家店
    2. 找不到標示 → 用地點標籤或 hashtag 猜「一家」
    """
    text = build_post_text(post)
    caption = post.get("caption") or post.get("text") or post.get("content") or ""
    overall_category = _category_of(text) or "其他"
    overall_city, overall_district = _area_from(caption)

    marked = _extract_marked_places(caption)
    if marked:
        # 整篇只提到一個縣市 → 沒寫地址的店也算在這個縣市(同名的店很多,有縣市才查得準)
        only_city = overall_city if len(set(CITY_RE.findall(caption))) == 1 else ""
        results = []
        for p in marked:
            block = "\n".join(p["lines"])
            city, district = _area_from(p["address"] or block)
            if len(marked) == 1:  # 只有一家店時,整篇貼文的地區資訊都算它的
                city, district = city or overall_city, district or overall_district
            elif not city:
                city = only_city
            results.append(ExtractedPlace(
                name=p["name"],
                branch="",
                city=city,
                district=district,
                address_hint=p["address"],
                category=_category_of(block, p["name"]) or overall_category,
                tags=[t for t in TAG_KEYWORDS if t in block][:5],
                confidence=0.85 if p["address"] else 0.7,
                evidence=p["lines"][0].strip()[:80],
                opening_hours=extract_opening_hours(block)
                    or (extract_opening_hours(caption) if len(marked) == 1 else ""),
            ))
        return Extraction(places=results)

    return _extract_single_place(post, text, caption)


# 店名常見的結尾 / 字眼
SHOP_WORD_RE = re.compile(
    r"(店|館|坊|屋|堂|舖|鋪|亭|俱樂部|咖啡|食堂|餐廳|酒館|酒吧|拉麵|火鍋|燒肉|甜點|冰室|茶室|"
    r"cafe|café|coffee|bistro|bar|kitchen|restaurant|bakery|club|brunch)(?=\s|$)",  # 要在詞的結尾
    re.I,
)
# 像在聊天的句子,不是店名
CHAT_WORD_RE = re.compile(r"今天|昨天|我|你|超|好吃|推薦|真的|覺得|吃到|大家|一定|喜歡|終於")
HANDLE_RE = re.compile(r"^\s*@[\w.]+\s*$")
SENTENCE_PUNCT_RE = re.compile(r"[！!？?，,。；;:：～~]")


def _guess_name_line(caption: str) -> tuple[str, str]:
    """
    沒有 🔎📌 標示時,從貼文開頭幾行猜店名。回傳 (店名, 依據的那一行),猜不到回傳 ("", "")。
    - 店家 IG 帳號(@xxx)的下一行,通常就是店名
    - 店名常有「店、俱樂部、咖啡、Cafe…」這類字
    - 店名很短,不會有「!、,。」這種句子的標點
    """
    best, best_line, best_score = "", "", 0
    after_handle = False
    lines = [l for l in caption.splitlines() if l.strip()][:10]
    for line in lines:
        if HANDLE_RE.match(line):
            after_handle = True
            continue
        name = _clean_name(line)
        bonus = 3 if after_handle else 0
        after_handle = False
        if (not name or len(name) > 30 or SENTENCE_PUNCT_RE.search(name)
                or NOT_NAME_RE.match(name) or re.match(r"^[\d$]", name)
                or ADDRESS_RE.search(name) or line.strip().startswith("#")
                or CHAT_WORD_RE.search(name)):
            continue
        score = bonus + (2 if SHOP_WORD_RE.search(name) else 0) + (1 if re.search(r"[A-Z]{2,}", name) else 0)
        if score > best_score:
            best, best_line, best_score = name, line.strip(), score
    return (best, best_line) if best_score >= 2 else ("", "")


def _extract_single_place(post: dict, text: str, caption: str) -> Extraction:
    """沒有標示時:用地點標籤、開頭的店名行、或 hashtag 猜一家店。"""
    hashtags = post.get("hashtags") or []
    if isinstance(hashtags, str):
        hashtags = hashtags.split()
    if not hashtags:  # 沒有另外給 hashtag 的話,從內文抓
        hashtags = re.findall(r"#([^\s#]+)", caption)
    hashtags = [h.lstrip("#").rstrip("】」』)）]>,，。!！") for h in hashtags]
    location_tag = (post.get("location_tag") or post.get("location") or "").strip()

    # 店名:地點標籤 > 開頭的店名行 > 非泛用的 hashtag
    line_name, line_evidence = _guess_name_line(caption)
    if location_tag:
        name, confidence, evidence = location_tag, 0.8, f"地點標籤:{location_tag}"
    elif line_name:
        name, confidence, evidence = line_name, 0.65, line_evidence[:80]
    else:
        candidates = [h for h in hashtags if not _is_generic_hashtag(h)]
        if not candidates:
            return Extraction(places=[])
        name, confidence, evidence = candidates[0], 0.55, f"#{candidates[0]}"

    # 分店:店名後面緊接的「XX店」
    branch = ""
    m = re.search(re.escape(name) + r"\s*([一-鿿]{1,4}店)", caption)
    if m:
        branch = m.group(1)

    # 地址 / 城市 / 行政區
    addr_match = ADDRESS_RE.search(caption)
    address_hint = addr_match.group(0) if addr_match else ""
    city_match = CITY_RE.search(address_hint or caption)
    district_match = DISTRICT_RE.search(address_hint or caption)

    # 分類:店名線索 + 內文關鍵字
    category = _category_of(text, name) or "其他"

    tags = [t for t in TAG_KEYWORDS if t in text][:5]

    return Extraction(places=[ExtractedPlace(
        name=name,
        branch=branch,
        city=city_match.group(1) if city_match else "",
        district=district_match.group(1) if district_match else "",
        address_hint=address_hint,
        category=category,
        tags=tags,
        confidence=confidence,
        evidence=evidence,
        opening_hours=extract_opening_hours(caption),
    )])


# 由 main() 的 --mock 設定;沒有金鑰時也會自動使用規則模式
FORCE_MOCK = False


def use_mock() -> bool:
    return FORCE_MOCK or not os.environ.get("ANTHROPIC_API_KEY")


# ---------------------------------------------------------------------------
# 2. 座標:地圖 API(不讓 AI 猜座標)
# ---------------------------------------------------------------------------

def geocode_google(query: str, api_key: str) -> dict | None:
    """Google Places API (New) Text Search。"""
    resp = requests.post(
        "https://places.googleapis.com/v1/places:searchText",
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress,places.location",
        },
        json={"textQuery": query, "languageCode": "zh-TW", "regionCode": "TW", "pageSize": 1},
        timeout=10,
    )
    resp.raise_for_status()
    places = resp.json().get("places") or []
    if not places:
        return None
    p = places[0]
    return {
        "provider": "google",
        "place_id": p.get("id"),
        "matched_name": (p.get("displayName") or {}).get("text", ""),
        "formatted_address": p.get("formattedAddress", ""),
        "lat": p["location"]["latitude"],
        "lng": p["location"]["longitude"],
    }


_last_nominatim_call = 0.0


def geocode_nominatim(query: str) -> dict | None:
    """備案:OpenStreetMap Nominatim(免金鑰,但每秒最多 1 次、小店常查不到)。"""
    global _last_nominatim_call
    wait = 1.1 - (time.time() - _last_nominatim_call)
    if wait > 0:
        time.sleep(wait)
    _last_nominatim_call = time.time()

    resp = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": query, "format": "jsonv2", "limit": 1, "countrycodes": "tw", "accept-language": "zh-TW"},
        headers={"User-Agent": "place-categorizer-student-project/0.1"},
        timeout=10,
    )
    resp.raise_for_status()
    results = resp.json()
    if not results:
        return None
    r = results[0]
    return {
        "provider": "nominatim",
        "place_id": f"osm:{r.get('osm_type')}/{r.get('osm_id')}",
        "matched_name": r.get("name", ""),
        "formatted_address": r.get("display_name", ""),
        "lat": float(r["lat"]),
        "lng": float(r["lon"]),
    }


def _geocode_queries(place: ExtractedPlace) -> list[str]:
    """由精準到寬鬆的查詢字串;前面的查不到就試下一個。"""
    area = place.city + place.district
    queries = [
        f"{place.name} {place.address_hint}" if place.address_hint else "",
        " ".join(x for x in [place.name, place.branch, area] if x),
        f"{place.name} {area}" if area else "",
        place.name,
        place.address_hint,  # 最後手段:只用地址(只能定位到路段,會被標記為需確認)
    ]
    seen, result = set(), []
    for q in queries:
        q = q.strip()
        if q and q not in seen:
            seen.add(q)
            result.append(q)
    return result


def geocode(place: ExtractedPlace) -> dict | None:
    google_key = os.environ.get("GOOGLE_MAPS_API_KEY")
    for query in _geocode_queries(place):
        try:
            geo = geocode_google(query, google_key) if google_key else geocode_nominatim(query)
        except requests.RequestException as e:
            print(f"  [geocode] 查詢失敗:{query} ({e})", file=sys.stderr)
            continue
        if geo:
            geo["query"] = query
            return geo
    return None


# ---------------------------------------------------------------------------
# 3. 交叉比對 + 組成最終結果
# ---------------------------------------------------------------------------

def _normalize(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())


def name_similarity(a: str, b: str) -> float:
    a, b = _normalize(a), _normalize(b)
    if not a or not b:
        return 0.0
    if a in b or b in a:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def verify_place(place: ExtractedPlace, geo: dict | None) -> dict:
    ai_conf = max(0.0, min(1.0, place.confidence))
    reasons: list[str] = []

    if geo is None:
        final_conf = ai_conf * 0.5
        reasons.append("地圖上找不到這個地點")
        match = 0.0
    else:
        match = name_similarity(place.name, geo["matched_name"])
        final_conf = ai_conf * (0.6 + 0.4 * match)
        if match < 0.5:
            reasons.append(f"地圖結果名稱「{geo['matched_name']}」與擷取的店名不太一致")
        if place.district and place.district not in geo["formatted_address"]:
            final_conf *= 0.8
            reasons.append(f"地圖地址不在貼文提到的「{place.district}」")

    if ai_conf < REVIEW_THRESHOLD:
        reasons.append("店名的把握度較低")

    final_conf = round(final_conf, 2)
    needs_review = final_conf < REVIEW_THRESHOLD or bool(reasons)

    return {
        "name": place.name,
        "branch": place.branch or None,
        "category": place.category,
        "tags": place.tags[:5],
        "region": {"city": place.city or None, "district": place.district or None},
        "address_hint": place.address_hint or None,
        "evidence": place.evidence,
        "opening_hours": place.opening_hours or None,
        "location": None if geo is None else {
            "lat": geo["lat"],
            "lng": geo["lng"],
            "formatted_address": geo["formatted_address"],
            "place_id": geo["place_id"],
            "provider": geo["provider"],
            "matched_name": geo["matched_name"],
            "name_match": round(match, 2),
            "query": geo.get("query"),
        },
        "ai_confidence": round(ai_conf, 2),
        "confidence": final_conf,
        "needs_review": needs_review,
        "review_reasons": reasons,
    }


def process_post(post: dict) -> dict:
    """處理一篇貼文 → 回傳處理後的資料(不寫檔)。FastAPI 可以直接呼叫這個。"""
    mock = use_mock()
    extraction = extract_places_rules(post) if mock else extract_places(post)
    places = [verify_place(p, geocode(p)) for p in extraction.places]

    if not places:
        status = "no_place"
    elif any(p["needs_review"] for p in places):
        status = "needs_review"
    else:
        status = "ok"

    return {
        "post_id": str(post.get("id") or post.get("post_id") or ""),
        "source_url": post.get("url"),
        "platform": post.get("platform") or post.get("source"),
        "status": status,
        "places": places,
        "extractor": "rules" if mock else "ai",
        "model": None if mock else MODEL,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# 批次處理:raw → processed / failed
# ---------------------------------------------------------------------------

def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def process_file(raw_path: Path, force: bool = False) -> str:
    out_path = PROCESSED_DIR / raw_path.name
    fail_path = FAILED_DIR / raw_path.name

    if out_path.exists() and not force:
        return "skipped"

    try:
        # utf-8-sig:相容 Windows 記事本存檔時加的 BOM
        post = json.loads(raw_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        print(f"  {raw_path.name} 不是合法的 JSON(檢查逗號/引號):{e}", file=sys.stderr)
        return "invalid_json"
    post.setdefault("id", raw_path.stem)

    try:
        result = process_post(post)
    except (anthropic.APIError, ExtractionError) as e:
        _write_json(fail_path, {
            "post_id": post["id"],
            "raw_file": str(raw_path.relative_to(BASE_DIR)),
            "error": f"{type(e).__name__}: {e}",
            "failed_at": datetime.now(timezone.utc).isoformat(),
        })
        return "failed"

    result["raw_file"] = str(raw_path.relative_to(BASE_DIR))
    _write_json(out_path, result)
    if fail_path.exists():
        fail_path.unlink()  # 之前失敗、這次成功 → 清掉失敗紀錄
    return result["status"]


def main() -> None:
    parser = argparse.ArgumentParser(description="AI-assisted place categorization")
    parser.add_argument("--file", type=Path, help="只處理指定的原始貼文 JSON")
    parser.add_argument("--force", action="store_true", help="已處理過的也重新處理")
    parser.add_argument("--mock", action="store_true", help="不呼叫 AI,用規則模式(免費)")
    args = parser.parse_args()

    global FORCE_MOCK
    FORCE_MOCK = args.mock
    if use_mock():
        print("※ 規則模式(沒有使用 AI):準確度較低,填入 ANTHROPIC_API_KEY 後會自動改用 AI\n")

    files = [args.file] if args.file else sorted(RAW_DIR.glob("*.json"))
    if not files:
        print(f"{RAW_DIR} 裡沒有貼文")
        return

    counts: dict[str, int] = {}
    for f in files:
        status = process_file(f, force=args.force)
        counts[status] = counts.get(status, 0) + 1
        print(f"{f.name:40s} {status}")

    print("\n統計:", ", ".join(f"{k}={v}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
