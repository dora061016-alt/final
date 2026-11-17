"""演算法與 Google Maps 連結的測試：python -m pytest"""

import itertools
import random
from urllib.parse import parse_qs, urlparse

import pytest

from app import google_maps, planner
from app.geo import format_distance, haversine
from app.domain import Point
from app.planner import CostTable, EndMode


def make_point(i: int, lat: float, lon: float) -> Point:
    return Point(id=f"p{i}", name=f"P{i}", latitude=lat, longitude=lon, place_id=i)


def random_points(n: int, seed: int) -> list[Point]:
    rng = random.Random(seed)
    return [make_point(i, 24.78 + rng.random() * 0.06, 120.92 + rng.random() * 0.08)
            for i in range(n)]


def brute_force_best(start, stops, end):
    """最笨的方法：用 itertools 列出全部排列，拿來驗證演算法"""
    costs = CostTable(start, stops, end)
    return min(costs.total(list(p)) for p in itertools.permutations(range(len(stops))))


# --- 距離 -----------------------------------------------------------------

def test_haversine_known_distance():
    # 清大 -> 新竹城隍廟，直線約 3.3 公里
    d = haversine(24.7961, 120.9967, 24.8044, 120.9655)
    assert 3100 < d < 3500


def test_haversine_same_point_is_zero():
    assert haversine(24.8, 120.9, 24.8, 120.9) == 0


def test_format_distance():
    assert format_distance(850.4) == "850 公尺"
    assert format_distance(1234) == "1.2 公里"
    assert format_distance(999.6) == "1.0 公里"


# --- 窮舉法要跟暴力法結果一樣 -------------------------------------------------

@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("mode", [EndMode.AUTO, EndMode.RETURN_TO_START, EndMode.FIXED])
def test_exact_matches_brute_force(seed, mode):
    pts = random_points(8, seed)
    start, stops, end_point = pts[0], pts[1:7], pts[7]
    route = planner.plan(start, stops, mode, end_point if mode is EndMode.FIXED else None)

    end = route.end
    expected = brute_force_best(start, stops, end)
    actual = sum(planner.leg_distances(route.all_points))
    assert actual == pytest.approx(expected)


def test_exact_search_handles_max_places_quickly():
    pts = random_points(10, seed=42)
    route = planner.plan(pts[0], pts[1:10], EndMode.RETURN_TO_START)
    assert sorted(p.id for p in route.stops) == sorted(p.id for p in pts[1:10])


# --- 近似演算法 ------------------------------------------------------------

def test_heuristic_visits_every_stop_once():
    pts = random_points(15, seed=7)
    costs = CostTable(pts[0], pts[1:], None)
    order = planner.heuristic_order(costs)
    assert sorted(order) == list(range(14))


def test_heuristic_close_to_optimal():
    pts = random_points(9, seed=3)
    costs = CostTable(pts[0], pts[1:], None)
    best = costs.total(planner.exact_order(costs))
    approx = costs.total(planner.heuristic_order(costs))
    assert approx <= best * 1.15  # 近似解不會比最佳解差太多


# --- 起終點模式 -------------------------------------------------------------

def test_points_on_a_line_are_visited_in_order():
    # 起點在最西邊，其他點由西往東排開，最短路線應該依序往東走
    start = make_point(0, 24.80, 120.90)
    stops = [make_point(i, 24.80, 120.90 + i * 0.01) for i in (3, 1, 4, 2)]
    route = planner.plan(start, stops)
    assert [p.place_id for p in route.stops] == [1, 2, 3, 4]
    assert route.end is None


def test_return_to_start_adds_return_point():
    pts = random_points(4, seed=1)
    route = planner.plan(pts[0], pts[1:], EndMode.RETURN_TO_START)
    assert route.end.is_return_point
    assert (route.end.latitude, route.end.longitude) == (pts[0].latitude, pts[0].longitude)


def test_fixed_end_is_last():
    pts = random_points(5, seed=2)
    route = planner.plan(pts[0], pts[1:4], EndMode.FIXED, pts[4])
    assert route.all_points[-1] == pts[4]


def test_optimize_false_keeps_order():
    pts = random_points(5, seed=5)
    stops = pts[1:]
    route = planner.plan(pts[0], stops, optimize=False)
    assert route.stops == stops


# --- Google Maps 連結 -------------------------------------------------------

def query_of(url: str) -> dict:
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


def test_current_location_origin_is_omitted():
    here = Point.current_location(24.79, 120.99)
    dest = make_point(1, 24.80, 120.97)
    q = query_of(google_maps.route_links([here, dest])[0].url)
    assert "origin" not in q
    assert q["destination"] == "24.8,120.97"
    assert q["api"] == "1"


def test_waypoints_are_joined_with_pipe():
    pts = random_points(4, seed=9)
    q = query_of(google_maps.route_links(pts)[0].url)
    assert q["waypoints"].split("|") == [pts[1].coordinate_text, pts[2].coordinate_text]


def test_long_route_is_split_into_segments():
    pts = random_points(8, seed=11)
    links = google_maps.route_links(pts, max_waypoints=3)
    assert len(links) == 2
    first, second = query_of(links[0].url), query_of(links[1].url)
    # 第一段的終點 = 第二段的起點
    assert first["destination"] == second["origin"] == pts[4].coordinate_text
    assert second["destination"] == pts[7].coordinate_text
    assert links[0].title.endswith("第 1 段")
