"""搜尋收藏的店家：打「生魚片」→ 找到貼文提到生魚片的店、海鮮丼、漁港。

做法（不用付費服務，全部是規則）：
1. 正規化：全形轉半形、不分大小寫、臺 → 台
2. 查詢擴展（query expansion）：查「生魚片」時，也查「刺身」「海鮮丼」「漁港」等相關詞
3. 多欄位加權：店名 > 分類 > 地址／區域 > 貼文內文，同義詞分數比原詞低
4. 每個關鍵字都要找得到（「咖啡 大安」= 咖啡 AND 大安），依總分排序

一篇貼文介紹好幾家店時，只看「這家店那一段」的內文，避免 A 店的生魚片讓 B 店也被找到。
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable, Optional

# ---------------------------------------------------------------------------
# 相關詞表：每一組的第一個詞是「代表詞」，顯示原因時用
#   same    = 意思一樣的說法（分數 ×0.8）
#   related = 會賣／會有這個東西的地方（分數 ×0.4）
# 查詢詞只要出現在 same 或 related 裡（或等於代表詞），整組都會被拿來搜尋。
# 要新增：照格式加一組就好。
# ---------------------------------------------------------------------------

SYNONYM_GROUPS: list[dict] = [
    {"same": ["生魚片", "刺身", "sashimi"],
     "related": ["海鮮丼", "丼飯", "壽司", "鮭魚", "鮪魚", "漁港", "魚市", "海產", "海鮮", "日式料理", "日本料理"]},
    {"same": ["壽司", "sushi", "握壽司"],
     "related": ["生魚片", "刺身", "日式料理", "日本料理", "迴轉"]},
    {"same": ["海鮮", "海產"],
     "related": ["漁港", "魚市", "生魚片", "刺身", "蝦", "蟹", "蚵", "魚湯", "熱炒"]},
    {"same": ["拉麵", "ramen"],
     "related": ["日式料理", "豚骨", "沾麵"]},
    {"same": ["咖啡", "coffee", "cafe", "café", "拿鐵", "latte", "手沖"],
     "related": ["咖啡廳", "咖啡館", "烘豆"]},
    {"same": ["甜點", "dessert", "蛋糕", "cake"],
     "related": ["下午茶", "塔", "千層", "布丁", "可麗露", "司康", "甜點店"]},
    {"same": ["早午餐", "brunch"],
     "related": ["早餐", "鬆餅", "班尼迪克", "吐司"]},
    {"same": ["燒肉", "烤肉", "yakiniku", "bbq"],
     "related": ["和牛", "wagyu", "牛舌", "炭火"]},
    {"same": ["火鍋", "鍋物", "hotpot"],
     "related": ["麻辣鍋", "涮涮鍋", "壽喜燒", "薑母鴨", "羊肉爐"]},
    {"same": ["冰", "剉冰", "雪花冰", "刨冰"],
     "related": ["冰品", "芒果冰", "豆花"]},
    {"same": ["酒吧", "bar", "調酒", "cocktail"],
     "related": ["小酒館", "居酒屋", "啤酒", "精釀"]},
    {"same": ["義大利麵", "pasta", "spaghetti"],
     # 不放「義式」：義式冰淇淋、義式咖啡也有「義式」，會找到不相關的店
     "related": ["披薩", "pizza", "燉飯", "千層麵", "義式料理", "義式餐廳", "義大利餐廳",
                 "白醬", "紅醬", "青醬", "奶油培根", "焗烤"]},
    {"same": ["海邊", "沙灘", "海灘"],
     "related": ["漁港", "海岸", "夕陽", "衝浪", "海景"]},
    {"same": ["爬山", "登山", "步道"],
     "related": ["山", "健行", "森林", "瀑布"]},
    {"same": ["拍照", "打卡", "網美"],
     "related": ["拍照景點", "景觀", "夜景", "藝術", "展覽"]},
    {"same": ["夜景"],
     "related": ["觀景台", "山", "夜市"]},
    {"same": ["逛街", "購物", "shopping"],
     "related": ["百貨", "商場", "選物店", "市集", "老街"]},
]

# 欄位權重：越重要的欄位找到，排越前面
FIELD_WEIGHTS = {"name": 5.0, "category": 3.0, "location": 2.0, "post": 1.0}
FIELD_LABELS = {"name": "店名", "category": "分類", "location": "地址", "post": "貼文"}
SAME_FACTOR = 0.8
RELATED_FACTOR = 0.4


def normalize(text: Optional[str]) -> str:
    """全形轉半形、轉小寫、臺 → 台、多個空白合成一個"""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text).lower().replace("臺", "台")
    return re.sub(r"\s+", " ", text).strip()


def expand(keyword: str) -> list[tuple[str, float]]:
    """一個關鍵字 → [(要搜尋的詞, 分數倍率)]，原詞倍率 1"""
    keyword = normalize(keyword)
    terms: dict[str, float] = {keyword: 1.0}
    for group in SYNONYM_GROUPS:
        same = [normalize(w) for w in group["same"]]
        related = [normalize(w) for w in group.get("related", [])]
        if keyword not in same:
            continue
        for word in same:
            terms[word] = max(terms.get(word, 0), SAME_FACTOR)
        for word in related:
            terms[word] = max(terms.get(word, 0), RELATED_FACTOR)
    terms[keyword] = 1.0
    return list(terms.items())


@dataclass
class SearchDoc:
    """一家店可以被搜尋的文字"""
    place_id: int
    name: str
    category: str = ""
    location: str = ""   # 地址 + 區域
    post: str = ""       # 貼文內文（多店貼文只取這家店那段）


@dataclass
class SearchHit:
    place_id: int
    score: float
    reason: str          # 給使用者看：為什麼找到這家，例如「貼文提到：刺身」


def _snippet(text: str, term: str, width: int = 12) -> str:
    """貼文中 term 前後一小段，讓使用者知道是哪句話提到"""
    i = text.find(term)
    if i < 0:
        return term
    start, end = max(0, i - width), min(len(text), i + len(term) + width)
    return ("…" if start else "") + text[start:end].replace("\n", " ") + ("…" if end < len(text) else "")


def search(docs: Iterable[SearchDoc], query: str) -> list[SearchHit]:
    keywords = [k for k in normalize(query).split(" ") if k]
    if not keywords:
        return []
    expanded = [expand(k) for k in keywords]
    hits: list[SearchHit] = []

    for doc in docs:
        fields = {
            "name": normalize(doc.name),
            "category": normalize(doc.category),
            "location": normalize(doc.location),
            "post": normalize(doc.post),
        }
        total = 0.0
        reasons: list[str] = []
        for keyword, terms in zip(keywords, expanded):
            best, best_reason = 0.0, ""
            for term, factor in terms:
                for field, text in fields.items():
                    if not text or term not in text:
                        continue
                    score = FIELD_WEIGHTS[field] * factor
                    if score > best:
                        best = score
                        label = FIELD_LABELS[field]
                        if field == "post":
                            best_reason = f"貼文提到「{term}」：{_snippet(text, term)}"
                        else:
                            best_reason = f"{label}有「{term}」"
                        if term != keyword:
                            best_reason += f"（和「{keyword}」相關）"
            if best == 0:          # 有一個關鍵字完全找不到 → 這家店不算
                break
            total += best
            reasons.append(best_reason)
        else:
            hits.append(SearchHit(doc.place_id, round(total, 2), "；".join(reasons)))

    hits.sort(key=lambda h: (-h.score, h.place_id))
    return hits


# ---------------------------------------------------------------------------
# 多店貼文：切出每家店自己的那段
# ---------------------------------------------------------------------------

def split_post_by_place(post: str, names: dict[int, str]) -> dict[int, str]:
    """一篇貼文 + 這篇裡的店名 → 每家店對應的段落。

    從「這家店的名字第一次出現的那行」開始，到「下一家店名出現的前一行」為止。
    貼文裡找不到店名的店，拿整篇（總比沒有好）。
    """
    if len(names) <= 1:
        return {pid: post for pid in names}
    lines = post.splitlines()
    norm_lines = [normalize(line) for line in lines]
    starts: dict[int, int] = {}
    for pid, name in names.items():
        key = normalize(name)
        for i, line in enumerate(norm_lines):
            if key and key in line:
                starts[pid] = i
                break
    order = sorted(starts.items(), key=lambda kv: kv[1])
    result = {pid: post for pid in names}
    for idx, (pid, start) in enumerate(order):
        end = order[idx + 1][1] if idx + 1 < len(order) else len(lines)
        result[pid] = "\n".join(lines[start:end])
    return result
