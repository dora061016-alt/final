"""路線規劃的主要流程：檢查請求、整理起終點、呼叫演算法、整理成 App 要顯示的格式。"""

from __future__ import annotations

from typing import Iterable, Optional

from . import config, google_maps, planner, semantic
from .domain import PlannedRoute, Point
from .geo import format_distance
from .models import (
    AppConfig, Category, CurrentLocationStart, MapLink, Place, PlaceEnd, PlaceOut,
    PlaceSearchOut, PlanRequest, ReturnToStartEnd, RouteOut, RoutePointOut,
)
from .planner import EndMode
from .repository import PlaceRepository
from .search import search


class RoutePlanningError(Exception):
    """使用者可以理解的錯誤，訊息會直接顯示在 App 上"""


class RouteService:
    def __init__(self, repository: PlaceRepository):
        self.repository = repository

    # ------------------------------------------------------------------
    # 查詢
    # ------------------------------------------------------------------

    def get_config(self) -> AppConfig:
        return AppConfig(max_places=config.MAX_PLACES,
                         max_waypoints_per_link=config.MAX_WAYPOINTS_PER_LINK)

    def list_categories(self) -> list[Category]:
        return self.repository.get_categories()

    def list_places(self, category_ids: Optional[Iterable[int]] = None) -> list[PlaceOut]:
        categories = {c.id: c for c in self.repository.get_categories()}
        wanted = set(category_ids) if category_ids else None
        result = []
        for place in self.repository.get_places():
            if wanted is not None and place.category_id not in wanted:
                continue
            category = categories.get(place.category_id)
            result.append(PlaceOut(
                **place.model_dump(),
                category_name=category.name if category else "未分類",
                color=category.color if category else config.DEFAULT_COLOR,
                selectable=place.has_coordinate,
                note=None if place.has_coordinate else "尚無座標，無法加入路線",
            ))
        return result

    def search_places(self, query: str) -> list[PlaceSearchOut]:
        """關鍵字搜尋，結果照相關程度排序（店名 > 分類 > 地址 > 貼文；同義詞分數較低）"""
        places = {p.id: p for p in self.list_places()}
        docs = self.repository.get_search_docs()
        hits = search(docs, query)
        # 關鍵字找不到、但意思相近的店，接在後面（有 Gemini 金鑰才會有）
        hits += semantic.similar(docs, query, semantic.cache_path(), exclude={h.place_id for h in hits})
        return [
            PlaceSearchOut(**places[h.place_id].model_dump(), score=h.score, match_reason=h.reason)
            for h in hits if h.place_id in places
        ]

    # ------------------------------------------------------------------
    # 規劃路線
    # ------------------------------------------------------------------

    def plan(self, request: PlanRequest) -> RouteOut:
        places = {p.id: p for p in self.repository.get_places()}
        notes: list[str] = []

        # 1. 起點
        excluded: set[int] = set()  # 起點、指定終點不需要再當停留點
        if isinstance(request.start, CurrentLocationStart):
            start = Point.current_location(request.start.latitude, request.start.longitude,
                                           request.start.name)
        else:
            start_place = self._find_routable(places, request.start.place_id, "起點")
            start = start_place.to_point()
            excluded.add(start_place.id)

        # 2. 終點
        end_point = None
        if isinstance(request.end, PlaceEnd):
            end_place = self._find_routable(places, request.end.place_id, "終點")
            end_point = end_place.to_point()
            excluded.add(end_place.id)
            end_mode = EndMode.FIXED
        elif isinstance(request.end, ReturnToStartEnd):
            end_mode = EndMode.RETURN_TO_START
        else:
            end_mode = EndMode.AUTO

        # 3. 停留點：去除重複、檢查上限與座標
        place_ids = list(dict.fromkeys(request.place_ids))
        if len(place_ids) > config.MAX_PLACES:
            raise RoutePlanningError(f"一次最多只能選 {config.MAX_PLACES} 個地點。")

        stops = []
        for place_id in place_ids:
            place = self._find_routable(places, place_id, "地點")
            if place_id in excluded:
                notes.append(f"「{place.name}」已經是起點或終點，不再重複停留。")
                continue
            stops.append(place.to_point())

        if not stops and end_mode is not EndMode.FIXED:
            raise RoutePlanningError("請至少選一個起點以外的地點。")

        # 4. 排序
        route = planner.plan(start, stops, end_mode, end_point, optimize=request.optimize)
        return self._to_output(route, notes)

    # ------------------------------------------------------------------
    # 內部工具
    # ------------------------------------------------------------------

    @staticmethod
    def _find_routable(places: dict[int, Place], place_id: int, role: str) -> Place:
        place = places.get(place_id)
        if place is None:
            raise RoutePlanningError(f"找不到{role}（id={place_id}），可能已被刪除。")
        if not place.has_coordinate:
            raise RoutePlanningError(f"「{place.name}」還沒有座標，暫時不能當作{role}。")
        return place

    def _to_output(self, route: PlannedRoute, notes: list[str]) -> RouteOut:
        colors = {c.id: c.color for c in self.repository.get_categories()}
        points = route.all_points
        legs = planner.leg_distances(points)
        total = sum(legs)

        out: list[RoutePointOut] = []
        for index, point in enumerate(points):
            if index == 0:
                kind, label, color = "start", "起", config.START_COLOR
            elif route.end is not None and index == len(points) - 1:
                kind, label, color = "end", "終", config.END_COLOR
            else:
                kind, label = "stop", str(index)
                color = colors.get(point.category_id, config.DEFAULT_COLOR)

            leg = legs[index - 1] if index > 0 else None
            out.append(RoutePointOut(
                id=point.id,
                name=point.name,
                latitude=point.latitude,
                longitude=point.longitude,
                kind=kind,
                label=label,
                color=color,
                place_id=point.place_id,
                distance_from_previous=leg,
                distance_text=f"距上一站 {format_distance(leg)}" if leg is not None else None,
                navigation_url=google_maps.navigation_url(point) if index > 0 else None,
                # 「回到起點」的終點跟起點重疊，地圖上不另外畫
                show_on_map=not point.is_return_point,
            ))

        return RouteOut(
            points=out,
            stop_place_ids=[p.place_id for p in route.stops],
            stop_count=len(route.stops),
            total_distance=total,
            total_distance_text=format_distance(total),
            google_maps_links=[MapLink(title=link.title, url=link.url)
                               for link in google_maps.route_links(points)],
            notes=notes,
        )
