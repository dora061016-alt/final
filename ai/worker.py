"""
AI 分類 × 黃子瑄的後端(backend/finalproject1.py)

流程(照 backend/API說明.md「給 AI 分類」那段):
    1. GET  /items?pending=true          拿 AI 還沒判斷的貼文
    2. 讀 text / page_title / page_description,找出店名、地區、地址、分類(一篇可多家)
    3a. 找到 → POST  /items/{id}/places   {"ai_status": "ok", "places": [...]}
    3b. 找不到 → PATCH /items/{id}         {"ai_status": "failed"}
    座標不用查,後端收到店家後會自動查。

使用方式(在專案最外層 final/ 執行;Mac 把 py 換成 python3):
    py ai/worker.py                 # 處理一次所有待判斷的貼文
    py ai/worker.py --watch 10      # 每 10 秒檢查一次新貼文(開著不關)
    py ai/worker.py --dry-run       # 只顯示會寫什麼,不真的寫回後端
    py ai/worker.py --base-url http://127.0.0.1:8001

沒有 ANTHROPIC_API_KEY → 使用規則模式(免費);有的話自動改用 AI。
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from datetime import datetime

import anthropic
import requests

import catogorization as cat

DEFAULT_BASE_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000")

# 後端是背景抓 IG 網頁內文;剛分享進來的貼文可能還沒抓完,先等一下再判斷
PREVIEW_GRACE_SECONDS = 30

URL_RE = re.compile(r"https?://\S+")
HASHTAG_RE = re.compile(r"#([^\s#]+)")

# IG 的 og:description / og:title 會在貼文前面加上讚數、帳號、日期,把它去掉
IG_PREFIXES = [
    # 1,234 likes, 56 comments - foodie on November 9, 2026: "內文"
    re.compile(r'^.{0,200}?\bon [A-Z][a-z]+ \d{1,2}, \d{4}\s*:\s*["“]?(.*?)["”]?\.?\s*$', re.S),
    # foodie on Instagram: "內文"
    re.compile(r'^.{0,100}?\bon Instagram\s*:\s*["“]?(.*?)["”]?\s*$', re.S),
    # 1,234 個讚、56 則留言 - foodie 於 2026年11月9日:「內文」
    re.compile(r"^.{0,200}?於\s*\d{4}\s*年.{0,15}?[:：]\s*[「“\"]?(.*?)[」”\"]?\s*$", re.S),
    # Instagram 上的 foodie:「內文」
    re.compile(r"^.{0,100}?Instagram\s*上的.{0,60}?[:：]\s*[「“\"]?(.*?)[」”\"]?\s*$", re.S),
]


THREADS_TITLE_RE = re.compile(r"\(@[\w.]+\)\s*(?:on Threads|在 Threads|於 Threads)", re.I)


def strip_ig_prefix(s: str | None) -> str:
    if not s:
        return ""
    s = s.strip()
    for pattern in IG_PREFIXES:
        m = pattern.match(s)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return s


def item_to_post(item: dict) -> dict:
    """把後端的貼文(item)轉成分類程式吃的格式。"""
    description = strip_ig_prefix(item.get("page_description"))
    title = strip_ig_prefix(item.get("page_title"))
    shared_text = URL_RE.sub("", item.get("text") or "").strip()

    # og:title 常常就是內文開頭,重複的就不要再放一次
    if title and description and (title in description or description.startswith(title[:30])):
        title = ""
    # Threads 的標題是「帳號名稱 (@帳號) on Threads」,只有帳號、沒有店家資訊
    if title and THREADS_TITLE_RE.search(title):
        title = ""

    caption = "\n".join(x for x in [description, shared_text] if x)
    return {
        "id": str(item["id"]),
        "url": item.get("url"),
        "platform": item.get("source_app"),
        "title": title,
        "caption": caption,
        "hashtags": HASHTAG_RE.findall(f"{title}\n{caption}"),
        "location_tag": "",
    }


def to_backend_place(p: cat.ExtractedPlace) -> dict:
    """ExtractedPlace → 後端 POST /items/{id}/places 的格式(name 必填,其他沒有就不傳)。"""
    name = p.name if not p.branch or p.branch in p.name else f"{p.name} {p.branch}"
    place = {"name": name, "category": p.category}
    area = p.city + p.district
    if area:
        place["area"] = area
    if p.address_hint:
        place["address"] = p.address_hint
    if p.opening_hours:
        place["opening_hours"] = p.opening_hours
    return place


def preview_probably_pending(item: dict) -> bool:
    if not item.get("url") or item.get("page_title") or item.get("page_description"):
        return False
    try:
        created = datetime.fromisoformat(item["created_at"])
    except (KeyError, TypeError, ValueError):
        return False
    return (datetime.now() - created).total_seconds() < PREVIEW_GRACE_SECONDS


def classify_item(item: dict) -> list[dict]:
    """回傳要寫回後端的店家清單;空清單代表判斷失敗。"""
    post = item_to_post(item)
    if not (post["title"] or post["caption"]):
        return []
    extraction = cat.extract_places_rules(post) if cat.use_mock() else cat.extract_places(post)
    places, seen = [], set()
    for p in extraction.places:
        bp = to_backend_place(p)
        key = bp["name"].lower()
        if key not in seen:
            seen.add(key)
            places.append(bp)
    return places


def run_once(base_url: str, dry_run: bool = False) -> dict:
    session = requests.Session()
    resp = session.get(f"{base_url}/items", params={"pending": "true"}, timeout=10)
    resp.raise_for_status()
    items = resp.json()

    counts = {"ok": 0, "failed": 0, "waiting": 0, "error": 0}
    for item in reversed(items):  # 後端回傳新的在前,舊的先處理
        preview = item.get("page_title") or item.get("text") or item.get("url") or ""
        label = f"#{item['id']:<4} {' '.join(preview.split())[:24]}"
        if preview_probably_pending(item):
            counts["waiting"] += 1
            print(f"{label}  … 網頁內文還在抓,下次再處理")
            continue
        try:
            places = classify_item(item)
        except (anthropic.APIError, cat.ExtractionError) as e:
            counts["error"] += 1
            print(f"{label}  ✗ AI 呼叫失敗,下次再試:{e}", file=sys.stderr)
            continue

        if places:
            summary = "、".join(f"{p['name']}({p['category']})" for p in places)
            print(f"{label}  ✓ {summary}")
            if not dry_run:
                session.post(f"{base_url}/items/{item['id']}/places",
                             json={"ai_status": "ok", "places": places}, timeout=10).raise_for_status()
            counts["ok"] += 1
        else:
            print(f"{label}  ✗ 看不出店名 → 交給使用者輸入")
            if not dry_run:
                session.patch(f"{base_url}/items/{item['id']}",
                              json={"ai_status": "failed"}, timeout=10).raise_for_status()
            counts["failed"] += 1
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="AI 分類:處理後端待判斷的貼文")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"後端網址(預設 {DEFAULT_BASE_URL})")
    parser.add_argument("--watch", type=float, metavar="秒", help="每隔幾秒檢查一次,開著不關")
    parser.add_argument("--dry-run", action="store_true", help="只顯示結果,不寫回後端")
    parser.add_argument("--mock", action="store_true", help="強制使用規則模式")
    args = parser.parse_args()

    cat.FORCE_MOCK = args.mock
    base_url = args.base_url.rstrip("/")
    print(f"後端:{base_url}  模式:{'規則(免費)' if cat.use_mock() else 'AI'}"
          f"{'  [dry-run,不會寫回]' if args.dry_run else ''}\n")

    while True:
        try:
            counts = run_once(base_url, args.dry_run)
            if any(counts.values()) or not args.watch:
                print(f"\n完成:成功 {counts['ok']}、看不出店名 {counts['failed']}、"
                      f"等待內文 {counts['waiting']}、錯誤 {counts['error']}")
        except requests.ConnectionError:
            print(f"連不到後端 {base_url},後端有啟動嗎?"
                  f"(py -m uvicorn finalproject1:app --reload --app-dir backend)", file=sys.stderr)
            if not args.watch:
                sys.exit(1)
        except requests.HTTPError as e:
            print(f"後端回傳錯誤:{e}", file=sys.stderr)
            if not args.watch:
                sys.exit(1)
        if not args.watch:
            break
        time.sleep(args.watch)


if __name__ == "__main__":
    main()
