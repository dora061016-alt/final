"""讀取分類與店家資料。

現在用假資料（MockPlaceRepository）。之後組員把資料存進資料庫後，
寫一個有 get_categories() 和 get_places() 的類別換掉即可，其他程式都不用改。
"""

from __future__ import annotations

from typing import Protocol

from .mock_data import MOCK_CATEGORIES, MOCK_PLACES
from .models import Category, Place


class PlaceRepository(Protocol):
    def get_categories(self) -> list[Category]: ...
    def get_places(self) -> list[Place]: ...


class MockPlaceRepository:
    def get_categories(self) -> list[Category]:
        return [Category(**row) for row in MOCK_CATEGORIES]

    def get_places(self) -> list[Place]:
        return [Place(**row) for row in MOCK_PLACES]
