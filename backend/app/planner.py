"""路線排序演算法：用直線距離找出總距離最短的停留順序。

- 停留點 <= EXACT_SEARCH_LIMIT：窮舉所有順序（搭配剪枝），保證最佳解
- 停留點更多：最近鄰居法排出初步順序，再用 2-opt 改良
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from . import config
from .geo import haversine
from .domain import PlannedRoute, Point


class EndMode(Enum):
    AUTO = "auto"                       # 不指定，最後一站就是終點
    RETURN_TO_START = "return_to_start"  # 回到起點
    FIXED = "fixed"                     # 指定終點


def distance(a: Point, b: Point) -> float:
    return haversine(a.latitude, a.longitude, b.latitude, b.longitude)


def leg_distances(points: list[Point]) -> list[float]:
    """每一段的距離，第 i 段 = points[i] -> points[i+1]"""
    return [distance(a, b) for a, b in zip(points, points[1:])]


class CostTable:
    """事先算好所有兩點間的距離，演算法就不用重複計算"""

    def __init__(self, start: Point, stops: list[Point], end: Optional[Point]):
        self.n = len(stops)
        self.from_start = [distance(start, s) for s in stops]
        self.between = [[distance(a, b) for b in stops] for a in stops]
        self.to_end = [distance(s, end) if end else 0.0 for s in stops]

    def step(self, last: Optional[int], nxt: int) -> float:
        return self.from_start[nxt] if last is None else self.between[last][nxt]

    def total(self, order: list[int]) -> float:
        """某個順序的總距離"""
        if not order:
            return 0.0
        cost = self.from_start[order[0]] + self.to_end[order[-1]]
        cost += sum(self.between[a][b] for a, b in zip(order, order[1:]))
        return cost


def exact_order(costs: CostTable) -> list[int]:
    """窮舉所有順序，找出總距離最短的（深度優先搜尋 + 剪枝）"""
    n = costs.n
    if n <= 1:
        return list(range(n))

    best_cost = float("inf")
    best_order: list[int] = []
    current: list[int] = []
    used = [False] * n

    def search(last: Optional[int], cost_so_far: float) -> None:
        nonlocal best_cost, best_order
        # 剪枝：目前已經比最佳解還長，就不用再往下試
        if cost_so_far >= best_cost:
            return
        if len(current) == n:
            total = cost_so_far + costs.to_end[last]
            if total < best_cost:
                best_cost, best_order = total, current.copy()
            return
        for nxt in range(n):
            if used[nxt]:
                continue
            used[nxt] = True
            current.append(nxt)
            search(nxt, cost_so_far + costs.step(last, nxt))
            current.pop()
            used[nxt] = False

    search(None, 0.0)
    return best_order


def heuristic_order(costs: CostTable) -> list[int]:
    """最近鄰居法 + 2-opt：速度快，但不保證是最佳解"""
    # 1. 最近鄰居法：每次都走到離目前位置最近、還沒去過的點
    remaining = set(range(costs.n))
    order: list[int] = []
    last: Optional[int] = None
    while remaining:
        nxt = min(remaining, key=lambda i: costs.step(last, i))
        order.append(nxt)
        remaining.remove(nxt)
        last = nxt

    # 2. 2-opt：把某一段路線反過來走，如果變短就保留，直到不能再改善
    improved = True
    while improved:
        improved = False
        for i in range(costs.n - 1):
            for j in range(i + 1, costs.n):
                candidate = order[:i] + order[i:j + 1][::-1] + order[j + 1:]
                if costs.total(candidate) + 1e-6 < costs.total(order):
                    order = candidate
                    improved = True
    return order


def plan(start: Point, stops: list[Point], end_mode: EndMode = EndMode.AUTO,
         end_point: Optional[Point] = None, optimize: bool = True) -> PlannedRoute:
    """規劃路線。optimize=False 時保留 stops 原本的順序（使用者手動調整的情況）"""
    if end_mode is EndMode.RETURN_TO_START:
        end = start.as_return_point()
    elif end_mode is EndMode.FIXED:
        if end_point is None:
            raise ValueError("指定終點模式需要 end_point")
        end = end_point
    else:
        end = None

    if not optimize:
        return PlannedRoute(start=start, stops=list(stops), end=end)

    costs = CostTable(start, stops, end)
    order = exact_order(costs) if len(stops) <= config.EXACT_SEARCH_LIMIT else heuristic_order(costs)
    return PlannedRoute(start=start, stops=[stops[i] for i in order], end=end)
