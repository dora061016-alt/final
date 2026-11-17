"""測試：把黃子瑄後端 GET /places 的資料轉成路線規劃的格式"""

import urllib.error

import pytest

from app.repository import BackendPlaceRepository, PlacesUnavailableError
from app.service import RouteService

# 照 backend/API說明.md 的格式
ROWS = [
    {"id": 1, "item_id": 3, "name": "安樓咖啡", "area": "基隆仁愛區", "category": "咖啡廳",
     "address": "基隆市仁愛區玉田里仁三路11-3號", "lat": 25.13, "lng": 121.74,
     "geo_status": "ok", "post_url": "https://www.instagram.com/reel/xxxx", "post_image_url": None},
    {"id": 2, "item_id": 3, "name": "查不到的小店", "category": "餐廳",
     "lat": None, "lng": None, "geo_status": "not_found", "post_url": "https://www.instagram.com/reel/xxxx"},
    {"id": 3, "item_id": 4, "name": "還沒分類的店", "category": None,
     "lat": 25.0, "lng": 121.5, "geo_status": "ok", "post_url": None},
]


def repo(rows=ROWS):
    return BackendPlaceRepository(base_url="http://test:8000/", fetch=lambda url, timeout: rows)


def test_converts_fields():
    places = {p.id: p for p in repo().get_places()}
    cafe = places[1]
    assert cafe.name == "安樓咖啡"
    assert cafe.category_id == 2
    assert (cafe.latitude, cafe.longitude) == (25.13, 121.74)
    assert cafe.source_url == "https://www.instagram.com/reel/xxxx"
    assert places[2].has_coordinate is False


def test_missing_category_goes_to_other():
    assert {p.id: p for p in repo().get_places()}[3].category_id == 6


def test_requests_places_endpoint():
    seen = []
    BackendPlaceRepository(base_url="http://test:8000/",
                           fetch=lambda url, timeout: seen.append(url) or []).get_places()
    assert seen == ["http://test:8000/places"]


def test_backend_down_raises_clear_error():
    def fail(url, timeout):
        raise urllib.error.URLError("connection refused")

    with pytest.raises(PlacesUnavailableError, match="finalproject1.py"):
        BackendPlaceRepository(fetch=fail).get_places()


def test_route_service_works_with_backend_data():
    service = RouteService(repo())
    out = {p.id: p for p in service.list_places()}
    assert out[1].category_name == "咖啡廳"
    assert out[2].selectable is False
