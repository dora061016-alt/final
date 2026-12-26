"""讀取分類與店家資料。

- BackendPlaceRepository：讀黃子瑄後端的 GET /places（單獨開 8001 時用）
- SQLitePlaceRepository：直接讀 places.db（掛進 finalproject1.py、只開 8000 時用）
- MockPlaceRepository：假資料（跑測試、或後端沒開時用）

用哪一個由 config.PLACES_SOURCE 決定。兩者都有 get_categories() 和 get_places()，
其他程式不用知道資料從哪裡來。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable, Optional, Protocol

from . import config
from .mock_data import MOCK_CATEGORIES, MOCK_PLACES, MOCK_POSTS
from .models import Category, Place
from .search import SearchDoc, split_post_by_place


class PlaceRepository(Protocol):
    def get_categories(self) -> list[Category]: ...
    def get_places(self) -> list[Place]: ...
    def get_search_docs(self) -> list[SearchDoc]: ...


def _category_names() -> dict[int, str]:
    return {c["id"]: c["name"] for c in config.CATEGORIES}


def _docs_without_posts(places: list[Place]) -> list[SearchDoc]:
    names = _category_names()
    return [SearchDoc(p.id, p.name, names.get(p.category_id, ""), p.address or "") for p in places]


class PlacesUnavailableError(Exception):
    """連不到黃子瑄的後端"""


class MockPlaceRepository:
    def get_categories(self) -> list[Category]:
        return [Category(**row) for row in MOCK_CATEGORIES]

    def get_places(self) -> list[Place]:
        return [Place(**row) for row in MOCK_PLACES]

    def get_search_docs(self) -> list[SearchDoc]:
        docs = _docs_without_posts(self.get_places())
        for doc in docs:
            doc.post = MOCK_POSTS.get(doc.place_id, "")
        return docs


def _http_get_json(url: str, timeout: float) -> object:
    with urllib.request.urlopen(url, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8"))


class BackendPlaceRepository:
    """讀黃子瑄後端的店家，把她的欄位轉成路線規劃用的格式：

    她的欄位            路線規劃的欄位
    lat / lng      →   latitude / longitude
    category（文字）→   category_id（編號，見 config.CATEGORIES）
    post_url       →   source_url
    """

    def __init__(self, base_url: str = config.PLACES_API_URL, timeout: float = 5.0,
                 fetch: Optional[Callable[[str, float], object]] = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._fetch = fetch or _http_get_json
        self._category_ids = {c["name"]: c["id"] for c in config.CATEGORIES}

    def get_categories(self) -> list[Category]:
        return [Category(**row) for row in config.CATEGORIES]

    def get_places(self) -> list[Place]:
        # 沒有座標的店也一起拿，App 會顯示「尚無座標，無法加入路線」
        url = f"{self.base_url}/places"
        try:
            rows = self._fetch(url, self.timeout)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise PlacesUnavailableError(
                f"連不到店家資料（{url}），請確認黃子瑄的後端（finalproject1.py）有開") from exc
        return [self._to_place(row) for row in rows]

    def get_search_docs(self) -> list[SearchDoc]:
        # 她的 /places 沒有貼文內文，只能搜店名、分類、地址
        return _docs_without_posts(self.get_places())

    def _to_place(self, row: dict) -> Place:
        return Place(
            id=row["id"],
            name=row.get("name") or "（未命名）",
            category_id=self._category_ids.get(row.get("category") or "", config.FALLBACK_CATEGORY_ID),
            latitude=row.get("lat"),
            longitude=row.get("lng"),
            address=row.get("address"),
            source_url=row.get("post_url"),
            opening_hours=row.get("opening_hours"),
        )


def make_repository() -> PlaceRepository:
    if config.PLACES_SOURCE == "mock":
        return MockPlaceRepository()
    return BackendPlaceRepository()


class SQLitePlaceRepository:
    """直接讀 backend/places.db（finalproject1.py 的資料庫），轉換方式跟 BackendPlaceRepository 一樣。

    路線規劃掛進 finalproject1.py（同一個伺服器、port 8000）時用這個，
    不用再透過 HTTP 繞一圈，也不用另外開 8001。
    """

    def __init__(self, db_path):
        import sqlite3  # 只有這個類別用得到
        from pathlib import Path

        self._sqlite3 = sqlite3
        self.db_path = Path(db_path)
        self._category_ids = {c["name"]: c["id"] for c in config.CATEGORIES}

    def get_categories(self) -> list[Category]:
        return [Category(**row) for row in config.CATEGORIES]

    def get_places(self) -> list[Place]:
        if not self.db_path.exists():
            return []
        conn = self._sqlite3.connect(self.db_path)
        conn.row_factory = self._sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT p.id, p.name, p.category, p.lat, p.lng, p.address, p.area, p.opening_hours, s.url AS post_url "
                "FROM places p JOIN shared_items s ON s.id = p.item_id ORDER BY p.id"
            ).fetchall()
        finally:
            conn.close()
        return [
            Place(
                id=r["id"],
                name=r["name"] or "（未命名）",
                category_id=self._category_ids.get(r["category"] or "", config.FALLBACK_CATEGORY_ID),
                latitude=r["lat"],
                longitude=r["lng"],
                address=r["address"],
                area=r["area"],
                source_url=r["post_url"],
                opening_hours=r["opening_hours"],
            )
            for r in rows
        ]

    def get_search_docs(self) -> list[SearchDoc]:
        """店名、分類、地址＋區域、來源貼文（標題＋簡介＋分享的文字）"""
        if not self.db_path.exists():
            return []
        conn = self._sqlite3.connect(self.db_path)
        conn.row_factory = self._sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT p.id, p.item_id, p.name, p.category, p.area, p.address, "
                "s.page_title, s.page_description, s.text "
                "FROM places p JOIN shared_items s ON s.id = p.item_id ORDER BY p.id"
            ).fetchall()
        finally:
            conn.close()

        # 同一篇貼文的店放一起，多店貼文切段
        by_item: dict[int, list] = {}
        for r in rows:
            by_item.setdefault(r["item_id"], []).append(r)
        docs = []
        for item_rows in by_item.values():
            first = item_rows[0]
            post = "\n".join(t for t in (first["page_title"], first["page_description"], first["text"]) if t)
            segments = split_post_by_place(post, {r["id"]: r["name"] or "" for r in item_rows})
            for r in item_rows:
                docs.append(SearchDoc(
                    place_id=r["id"],
                    name=r["name"] or "",
                    category=r["category"] or "",
                    location=" ".join(t for t in (r["address"], r["area"]) if t),
                    post=segments[r["id"]],
                ))
        return docs
