"""
更正介面的資料層:讓使用者確認 / 修改 / 刪除 AI 擷取的地點。

修改會直接更新 data/processed/places/<post_id>.json,
並在每個地點的 "corrections" 保留修改紀錄(AI 原本的答案),之後可用來統計 AI 準確率。
原始貼文 data/raw/ 永遠不會被修改。

    from corrections import list_needs_review, confirm_place, correct_place, remove_place
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import catogorization
from catogorization import CATEGORIES, _write_json

EDITABLE_FIELDS = {"name", "branch", "category", "tags", "location"}
_POST_ID_RE = re.compile(r"^[A-Za-z0-9_\-]+$")


class NotFound(Exception):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _post_path(post_id: str) -> Path:
    # 只允許英數、底線、減號,避免有人用 "../" 讀到別的檔案
    if not _POST_ID_RE.match(post_id):
        raise NotFound(f"不合法的 post_id:{post_id}")
    path = catogorization.PROCESSED_DIR / f"{post_id}.json"
    if not path.exists():
        raise NotFound(f"找不到貼文:{post_id}")
    return path


def load_post(post_id: str) -> dict:
    return json.loads(_post_path(post_id).read_text(encoding="utf-8-sig"))


def _get_place(post: dict, index: int) -> dict:
    if not 0 <= index < len(post["places"]):
        raise NotFound(f"貼文 {post['post_id']} 沒有第 {index} 個地點")
    return post["places"][index]


def _refresh_status(post: dict) -> None:
    if not post["places"]:
        post["status"] = "no_place"
    elif any(p["needs_review"] for p in post["places"]):
        post["status"] = "needs_review"
    else:
        post["status"] = "ok"


def _mark_confirmed(place: dict) -> None:
    place["needs_review"] = False
    place["user_confirmed"] = True
    place["review_reasons"] = []
    place["confidence"] = 1.0


def _save(post_id: str, post: dict) -> dict:
    _refresh_status(post)
    post["updated_at"] = _now()
    _write_json(_post_path(post_id), post)
    return post


# ---------------------------------------------------------------------------
# 給 API / App 呼叫的四個動作
# ---------------------------------------------------------------------------

def list_needs_review() -> list[dict]:
    """所有需要使用者確認的地點(給「待確認」清單用)。"""
    items = []
    for path in sorted(catogorization.PROCESSED_DIR.glob("*.json")):
        post = json.loads(path.read_text(encoding="utf-8-sig"))
        for i, place in enumerate(post["places"]):
            if place["needs_review"]:
                items.append({
                    "post_id": post["post_id"],
                    "place_index": i,
                    "source_url": post.get("source_url"),
                    "place": place,
                })
    return items


def confirm_place(post_id: str, index: int) -> dict:
    """使用者按「確認無誤」。"""
    post = load_post(post_id)
    place = _get_place(post, index)
    place.setdefault("corrections", []).append({"at": _now(), "action": "confirm", "changes": {}})
    _mark_confirmed(place)
    return _save(post_id, post)


def correct_place(post_id: str, index: int, changes: dict) -> dict:
    """
    使用者修改地點。changes 只需要放有改的欄位,例如:
        {"name": "好滴咖啡", "category": "咖啡廳"}
        {"location": {"lat": 25.04, "lng": 121.56, "formatted_address": "台北市..."}}
    """
    unknown = set(changes) - EDITABLE_FIELDS
    if unknown:
        raise ValueError(f"不能修改這些欄位:{', '.join(sorted(unknown))}")
    if not changes:
        raise ValueError("沒有任何修改")

    # 驗證
    if "name" in changes and not str(changes["name"]).strip():
        raise ValueError("店名不能是空的")
    if "category" in changes and changes["category"] not in CATEGORIES:
        raise ValueError(f"分類只能是:{'、'.join(CATEGORIES)}")
    if "tags" in changes:
        if not isinstance(changes["tags"], list) or not all(isinstance(t, str) for t in changes["tags"]):
            raise ValueError("tags 必須是文字陣列")
        changes["tags"] = [t.strip() for t in changes["tags"] if t.strip()][:5]
    if "location" in changes:
        loc = changes["location"]
        try:
            lat, lng = float(loc["lat"]), float(loc["lng"])
        except (TypeError, KeyError, ValueError):
            raise ValueError("location 需要數字格式的 lat 和 lng")
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise ValueError("座標超出範圍")

    post = load_post(post_id)
    place = _get_place(post, index)

    diff = {}
    for field, new in changes.items():
        if field == "name":
            new = str(new).strip()
        elif field == "branch":
            new = (str(new).strip() or None) if new is not None else None
        elif field == "location":
            old_addr = (place.get("location") or {}).get("formatted_address", "")
            new = {
                "lat": float(new["lat"]),
                "lng": float(new["lng"]),
                "formatted_address": new.get("formatted_address") or old_addr,
                "place_id": None,
                "provider": "user",
                "matched_name": changes.get("name", place["name"]),
                "name_match": 1.0,
                "query": None,
            }
        if place.get(field) != new:
            diff[field] = {"from": place.get(field), "to": new}
            place[field] = new

    place.setdefault("corrections", []).append({"at": _now(), "action": "edit", "changes": diff})
    _mark_confirmed(place)
    return _save(post_id, post)


def remove_place(post_id: str, index: int) -> dict:
    """AI 抓錯了(這根本不是地點),整筆刪掉。刪除紀錄留在貼文的 removed_places。"""
    post = load_post(post_id)
    place = _get_place(post, index)
    post["places"].pop(index)
    post.setdefault("removed_places", []).append({"at": _now(), "place": place})
    return _save(post_id, post)
