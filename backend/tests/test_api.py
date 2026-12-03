"""API 測試：模擬 iOS App 呼叫後端"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
NTHU = {"type": "current_location", "latitude": 24.7961, "longitude": 120.9967}


def plan(**body):
    return client.post("/api/routes/plan", json=body)


def test_config():
    assert client.get("/api/config").json()["max_places"] == 8


def test_places_have_color_and_selectable_flag():
    places = {p["id"]: p for p in client.get("/api/places").json()}
    assert places[1]["color"] == "#E4572E"
    assert places[1]["selectable"] is True
    assert places[13]["selectable"] is False
    assert places[13]["note"] == "尚無座標，無法加入路線"


def test_places_filter_by_category():
    places = client.get("/api/places", params={"category_ids": [2]}).json()
    assert {p["name"] for p in places} == {"轉角咖啡", "山腳咖啡", "古早味雪花冰", "IG 神秘甜點店"}


def test_plan_from_current_location():
    res = plan(start=NTHU, end={"type": "auto"}, place_ids=[6, 8, 4])
    assert res.status_code == 200
    data = res.json()
    kinds = [p["kind"] for p in data["points"]]
    assert kinds == ["start", "stop", "stop", "stop"]
    assert [p["label"] for p in data["points"]] == ["起", "1", "2", "3"]
    # 從清大出發，十八尖山最近，城隍廟最遠
    assert data["stop_place_ids"] == [8, 4, 6]
    assert data["points"][0]["navigation_url"] is None
    assert data["points"][1]["distance_text"].startswith("距上一站")
    assert data["google_maps_links"][0]["title"] == "用 Google Maps 開啟整條路線"


def test_return_to_start_hides_duplicate_marker():
    data = plan(start=NTHU, end={"type": "return_to_start"}, place_ids=[6, 8]).json()
    last = data["points"][-1]
    assert last["kind"] == "end" and last["label"] == "終"
    assert last["show_on_map"] is False


def test_start_and_end_places_are_not_repeated_as_stops():
    data = plan(start={"type": "place", "place_id": 10},
                end={"type": "place", "place_id": 9},
                place_ids=[10, 6, 9, 7]).json()
    assert data["stop_place_ids"] == [7, 6]
    assert data["points"][-1]["place_id"] == 9
    assert len(data["notes"]) == 2


def test_manual_order_is_kept_when_not_optimizing():
    data = plan(start=NTHU, place_ids=[6, 8, 4], optimize=False).json()
    assert data["stop_place_ids"] == [6, 8, 4]


def test_place_without_coordinate_is_rejected():
    res = plan(start=NTHU, place_ids=[13])
    assert res.status_code == 400
    assert "還沒有座標" in res.json()["detail"]


def test_too_many_places_is_rejected():
    res = plan(start=NTHU, place_ids=[1, 2, 3, 4, 5, 6, 7, 8, 9])
    assert res.status_code == 400
    assert "最多只能選 8 個" in res.json()["detail"]


def test_unknown_place_is_rejected():
    res = plan(start=NTHU, place_ids=[999])
    assert res.status_code == 400


def test_empty_selection_is_rejected():
    res = plan(start=NTHU, place_ids=[])
    assert res.status_code == 400


def test_places_include_opening_hours():
    places = {p["id"]: p for p in client.get("/api/places").json()}
    assert places[4]["opening_hours"] == "13:00–19:00｜週三公休"
    assert places[1]["opening_hours"] is None      # 貼文沒寫
