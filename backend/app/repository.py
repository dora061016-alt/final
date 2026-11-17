"""讀取分類與店家資料。

- BackendPlaceRepository：讀黃子瑄後端的 GET /places（正式使用）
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
from .mock_data import MOCK_CATEGORIES, MOCK_PLACES
from .models import Category, Place


class PlaceRepository(Protocol):
    def get_categories(self) -> list[Category]: ...
    def get_places(self) -> list[Place]: ...


class PlacesUnavailableError(Exception):
    """連不到黃子瑄的後端"""


class MockPlaceRepository:
    def get_categories(self) -> list[Category]:
        return [Category(**row) for row in MOCK_CATEGORIES]

    def get_places(self) -> list[Place]:
        return [Place(**row) for row in MOCK_PLACES]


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

    def _to_place(self, row: dict) -> Place:
        return Place(
            id=row["id"],
            name=row.get("name") or "（未命名）",
            category_id=self._category_ids.get(row.get("category") or "", config.FALLBACK_CATEGORY_ID),
            latitude=row.get("lat"),
            longitude=row.get("lng"),
            address=row.get("address"),
            source_url=row.get("post_url"),
        )


def make_repository() -> PlaceRepository:
    if config.PLACES_SOURCE == "mock":
        return MockPlaceRepository()
    return BackendPlaceRepository()
