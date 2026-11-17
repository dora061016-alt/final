"""產生 Google Maps 導航連結（Google Maps URLs，免費、不需要 API Key）。

有裝 Google Maps App 會直接開 App，沒裝則開瀏覽器。
不帶 travelmode，讓使用者在 Google Maps 裡自己選交通方式。
"""

from __future__ import annotations

from typing import Optional, Sequence
from urllib.parse import urlencode

from . import config
from .domain import Link, Point

BASE_URL = "https://www.google.com/maps/dir/"


def make_url(destination: Point, origin: Optional[Point] = None,
             waypoints: Sequence[Point] = ()) -> str:
    params = {"api": "1"}
    # 起點是目前位置時不帶 origin，Google Maps 會自動用手機定位
    if origin is not None and not origin.is_current_location:
        params["origin"] = origin.coordinate_text
    params["destination"] = destination.coordinate_text
    if waypoints:
        params["waypoints"] = "|".join(p.coordinate_text for p in waypoints)
    return f"{BASE_URL}?{urlencode(params)}"


def navigation_url(destination: Point) -> str:
    """從目前位置導航到單一地點（搭大眾運輸時用）"""
    return make_url(destination)


def route_links(points: Sequence[Point],
                max_waypoints: int = config.MAX_WAYPOINTS_PER_LINK) -> list[Link]:
    """整條路線的連結。途經點太多時拆成多段，每段的終點就是下一段的起點。"""
    if len(points) < 2:
        return []

    segments: list[str] = []
    seg_start = 0
    last = len(points) - 1
    while seg_start < last:
        seg_end = min(seg_start + max_waypoints + 1, last)
        segments.append(make_url(
            destination=points[seg_end],
            origin=points[seg_start],
            waypoints=points[seg_start + 1:seg_end],
        ))
        seg_start = seg_end

    if len(segments) == 1:
        return [Link(title="用 Google Maps 開啟整條路線", url=segments[0])]
    return [Link(title=f"用 Google Maps 開啟第 {i} 段", url=url)
            for i, url in enumerate(segments, start=1)]
