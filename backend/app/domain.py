"""演算法
內部使用的資料（純 Python，不依賴 FastAPI / pydantic，方便單獨測試）"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Point:
    """路線上的一個點（店家、目前位置，或「回到起點」）"""
    id: str
    name: str
    latitude: float
    longitude: float
    category_id: Optional[int] = None
    place_id: Optional[int] = None
    is_current_location: bool = False
    is_return_point: bool = False

    @property
    def coordinate_text(self) -> str:
        """Google Maps 網址用的 "緯度,經度" """
        return f"{self.latitude},{self.longitude}"

    @classmethod
    def current_location(cls, latitude: float, longitude: float, name: Optional[str] = None) -> "Point":
        """
        起點：目前位置，或使用者自己選的地點（有 name，例如「新竹火車站」）。
        自己選的地點不是「目前位置」：Google Maps 連結要帶上起點，
        不然別人打開分享的路線時，會從他自己的位置出發。
        """
        custom = (name or "").strip()
        return cls(id="current-location", name=custom or "目前位置",
                   latitude=latitude, longitude=longitude, is_current_location=not custom)

    def as_return_point(self) -> "Point":
        """「回到起點」用：同一個位置，但 id 不同"""
        return Point(id=f"{self.id}-return", name=f"回到{self.name}",
                     latitude=self.latitude, longitude=self.longitude,
                     category_id=self.category_id, place_id=self.place_id,
                     is_return_point=True)


@dataclass
class PlannedRoute:
    start: Point
    stops: list[Point]
    end: Optional[Point]  # None 代表最後一站就是終點

    @property
    def all_points(self) -> list[Point]:
        return [self.start, *self.stops, *([self.end] if self.end else [])]


@dataclass(frozen=True)
class Link:
    title: str
    url: str
