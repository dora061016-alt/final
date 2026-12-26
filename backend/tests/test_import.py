"""匯入流程（finalproject1.py）的測試：清網址、重新分享、交給 App 找座標。

用暫時的資料庫（PLACES_DB），不會動到 backend/places.db 裡的真資料；
也不會連網路（抓貼文內文的函式換成什麼都不做）。
"""
import os
import sys
import tempfile
from pathlib import Path

import pytest

# 一定要在 import finalproject1 之前設定，它一 import 就會建立資料庫
os.environ["PLACES_DB"] = str(Path(tempfile.mkdtemp()) / "test_places.db")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import finalproject1 as backend  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from app.main import use_repository  # noqa: E402
from app.repository import make_repository  # noqa: E402

# finalproject1 一 import 就把路線規劃的資料來源換成資料庫；
# 換回原本的假資料（conftest 設的 PLACES_SOURCE=mock），不然會影響路線規劃、搜尋的測試
use_repository(make_repository())


@pytest.fixture
def client(monkeypatch):
    # 不連網路：抓貼文內文、查座標都不真的做
    monkeypatch.setattr(backend, "save_preview", lambda *args, **kwargs: None)
    monkeypatch.setattr(backend, "GOOGLE_API_KEY", None)
    monkeypatch.setattr(backend, "USE_OSM", False)
    with backend.get_conn() as conn:
        conn.execute("DELETE FROM places")
        conn.execute("DELETE FROM shared_items")
    return TestClient(backend.app)


# ---------- 清網址 ----------

@pytest.mark.parametrize("url", [
    "https://www.instagram.com/reel/ABC123/?igsh=xyz",
    "https://www.instagram.com/reel/ABC123/?evlk=YmVk",        # IG App 新的追蹤碼
    "https://www.instagram.com/reel/ABC123/?utm_source=ig_web",
    "https://www.instagram.com/reel/ABC123/",
])
def test_instagram_links_drop_everything_after_question_mark(url):
    assert backend.clean_url(url) == "https://www.instagram.com/reel/ABC123"


def test_other_sites_keep_real_parameters():
    url = "https://example.com/page?id=3&utm_source=line"
    assert backend.clean_url(url) == "https://example.com/page?id=3"


# ---------- 重新分享 ----------

def share(client, url):
    response = client.post("/import", json={"url": url, "source_app": "instagram"})
    assert response.status_code == 200
    return response.json()


def test_same_post_with_different_tracking_codes_is_saved_once(client):
    first = share(client, "https://www.instagram.com/reel/ABC123/?igsh=aaa")
    client.post(f"/items/{first['id']}/places",
                json={"ai_status": "ok", "places": [{"name": "屋外關東煮", "category": "餐廳"}]})
    second = share(client, "https://www.instagram.com/reel/ABC123/?evlk=bbb")
    assert second == {"id": first["id"], "status": "already_saved"}


def test_resharing_after_deleting_all_places_runs_again(client):
    first = share(client, "https://www.instagram.com/reel/ABC123/")
    item = client.post(f"/items/{first['id']}/places",
                       json={"ai_status": "ok", "places": [{"name": "屋外關東煮", "category": "餐廳"}]}).json()
    client.delete(f"/places/{item['places'][0]['id']}")

    again = share(client, "https://www.instagram.com/reel/ABC123/")
    assert again == {"id": first["id"], "status": "saved"}
    # AI 結果清掉，會重新出現在「AI 還沒判斷」的清單
    pending = client.get("/items", params={"pending": True}).json()
    assert [i["id"] for i in pending] == [first["id"]]


def test_sharing_again_while_ai_is_still_working_says_already_saved(client):
    first = share(client, "https://www.instagram.com/reel/ABC123/")
    again = share(client, "https://www.instagram.com/reel/ABC123/?igsh=zzz")
    assert again == {"id": first["id"], "status": "already_saved"}
    assert len(client.get("/items").json()) == 1


def test_sharing_again_while_waiting_in_review_says_already_saved(client):
    first = share(client, "https://www.instagram.com/reel/ABC123/")
    client.patch(f"/items/{first['id']}", json={"ai_status": "failed"})
    again = share(client, "https://www.instagram.com/reel/ABC123/")
    assert again == {"id": first["id"], "status": "already_saved"}


def test_same_reel_with_different_link_styles_is_recognised(client):
    first = share(client, "https://www.instagram.com/reel/ABC123/")
    for url in ["https://instagram.com/reels/ABC123/",
                "https://www.instagram.com/p/ABC123/?img_index=1",
                "https://m.instagram.com/reel/ABC123"]:
        assert share(client, url) == {"id": first["id"], "status": "already_saved"}
    # 代碼不同 = 不同貼文
    other = share(client, "https://www.instagram.com/reel/ABC1234/")
    assert other["status"] == "saved" and other["id"] != first["id"]


# ---------- 找座標交給 App ----------

def test_without_google_key_new_places_go_to_the_app_for_apple_maps(client):
    first = share(client, "https://www.instagram.com/reel/ABC123/")
    item = client.post(f"/items/{first['id']}/places",
                       json={"ai_status": "ok",
                             "places": [{"name": "屋外關東煮", "address": "新竹市東區食品路602號"}]}).json()
    place = client.get(f"/places/{item['places'][0]['id']}").json()
    assert place["geo_status"] == "not_found"   # App 的 AutoLocate 會接手
    assert place["lat"] is None


def test_coordinates_from_the_app_are_saved_as_manual(client):
    first = share(client, "https://www.instagram.com/reel/ABC123/")
    item = client.post(f"/items/{first['id']}/places",
                       json={"ai_status": "ok", "places": [{"name": "屋外關東煮"}]}).json()
    place_id = item["places"][0]["id"]
    patched = client.patch(f"/places/{place_id}", json={"lat": 24.7964, "lng": 120.9643}).json()
    assert (patched["lat"], patched["lng"], patched["geo_status"]) == (24.7964, 120.9643, "manual")


# ---------- 筆記 ----------

def test_notes_can_be_saved_and_cleared(client):
    first = share(client, "https://www.instagram.com/reel/ABC123/")
    item = client.post(f"/items/{first['id']}/places",
                       json={"ai_status": "ok", "places": [{"name": "屋外關東煮"}]}).json()
    place_id = item["places"][0]["id"]
    saved = client.patch(f"/places/{place_id}", json={"notes": "這家很好吃，下次點蘿蔔"}).json()
    assert saved["notes"] == "這家很好吃，下次點蘿蔔"
    assert saved["geo_status"] == "not_found"      # 只改筆記不會動到座標狀態
    cleared = client.patch(f"/places/{place_id}", json={"notes": ""}).json()
    assert cleared["notes"] == ""


# ---------- 貼文封面圖 ----------

def add_place(client, url):
    first = share(client, url)
    item = client.post(f"/items/{first['id']}/places",
                       json={"ai_status": "ok", "places": [{"name": "測試店"}]}).json()
    return first["id"], item["places"][0]["id"]


def test_instagram_photo_is_downloaded_and_served(client, monkeypatch):
    item_id, place_id = add_place(client, "https://www.instagram.com/reel/PHOTO1/")
    # 假裝下載成功：寫一個小檔案當作照片
    def fake_save(iid, url):
        backend.PHOTO_DIR.mkdir(exist_ok=True)
        backend.photo_path(iid).write_bytes(b"\xff\xd8fake-jpeg")
        return True
    monkeypatch.setattr(backend, "save_photo", fake_save)
    backend.update_row(item_id, image_url="https://cdn.example/photo.jpg")
    response = client.get(f"/places/{place_id}/photo")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    # 刪掉貼文，照片也一起刪
    client.delete(f"/items/{item_id}")
    assert not backend.photo_path(item_id).exists()


def test_threads_posts_have_no_photo(client, monkeypatch):
    monkeypatch.setattr(backend, "save_photo", lambda *a: pytest.fail("Threads 不應該下載照片"))
    _, place_id = add_place(client, "https://www.threads.com/@someone/post/XYZ")
    assert client.get(f"/places/{place_id}/photo").status_code == 404


# ---------- 自訂起點 ----------

def test_route_can_start_from_a_named_custom_point(client):
    places = client.get("/api/places").json()
    ids = [p["id"] for p in places if p["selectable"]][:2]
    body = {"start": {"type": "current_location", "latitude": 24.8016, "longitude": 120.9716,
                      "name": "新竹火車站"},
            "end": {"type": "auto"}, "place_ids": ids, "optimize": True}
    route = client.post("/api/routes/plan", json=body).json()
    assert route["points"][0]["name"] == "新竹火車站"
    # 沒給名字還是「目前位置」
    del body["start"]["name"]
    assert client.post("/api/routes/plan", json=body).json()["points"][0]["name"] == "目前位置"


@pytest.mark.parametrize("url,expected", [
    ("https://www.instagram.com/reel/DY4C8XryyHI", "https://www.instagram.com/p/DY4C8XryyHI/media/?size=l"),
    ("https://www.instagram.com/p/ABC_12-x", "https://www.instagram.com/p/ABC_12-x/media/?size=l"),
    ("https://www.threads.com/@a/post/XYZ", None),
    ("https://www.instagram.com/someone", None),
])
def test_instagram_media_url_has_no_play_button_version(url, expected):
    """reels 的預覽圖中間有播放鍵，改抓 /p/代碼/media/?size=l 的原圖"""
    assert backend.instagram_media_url(url) == expected


# ---------- 收藏的路線 ----------

ROUTE = {"points": [{"id": "current-location", "name": "目前位置"}], "stop_place_ids": [1, 2],
         "stop_count": 2, "total_distance_text": "1.2 公里", "google_maps_links": [], "notes": []}
REQUEST = {"start": {"type": "current_location", "latitude": 24.8, "longitude": 120.97},
           "end": {"type": "auto"}, "place_ids": [1, 2], "optimize": True}


@pytest.fixture
def routes(client):
    with backend.get_conn() as conn:
        conn.execute("DELETE FROM saved_routes")
    return client


def test_save_route_into_folder_and_list_by_folder(routes):
    saved = routes.post("/routes", json={"folder": " 宜蘭遊 ", "name": "Day1",
                                         "request": REQUEST, "route": ROUTE}).json()
    assert (saved["folder"], saved["name"]) == ("宜蘭遊", "Day1")      # 前後空白會去掉
    assert saved["route"]["stop_place_ids"] == [1, 2]                 # 整條路線原樣存回來
    routes.post("/routes", json={"folder": "宜蘭遊", "name": "Day2", "request": REQUEST, "route": ROUTE})
    routes.post("/routes", json={"folder": "新竹美食", "name": "下午", "request": REQUEST, "route": ROUTE})

    folders = routes.get("/routes/folders").json()
    assert folders == [{"folder": "新竹美食", "count": 1}, {"folder": "宜蘭遊", "count": 2}]
    names = [r["name"] for r in routes.get("/routes", params={"folder": "宜蘭遊"}).json()]
    assert names == ["Day2", "Day1"]


def test_rename_move_and_delete_route(routes):
    saved = routes.post("/routes", json={"folder": "宜蘭遊", "name": "Day1",
                                         "request": REQUEST, "route": ROUTE}).json()
    moved = routes.patch(f"/routes/{saved['id']}", json={"name": "第一天", "folder": "宜蘭三天兩夜"}).json()
    assert (moved["name"], moved["folder"]) == ("第一天", "宜蘭三天兩夜")
    assert routes.delete(f"/routes/{saved['id']}").json() == {"status": "deleted"}
    assert routes.get("/routes").json() == []
    assert routes.delete(f"/routes/{saved['id']}").status_code == 404


def test_route_name_and_folder_are_required(routes):
    bad = routes.post("/routes", json={"folder": "  ", "name": "Day1", "request": REQUEST, "route": ROUTE})
    assert bad.status_code == 422


def test_replace_saved_route_with_edited_version(routes):
    """從收藏的路線改過之後按「取代」：同一筆收藏換成新的路線，名稱和類別不變"""
    saved = routes.post("/routes", json={"folder": "宜蘭遊", "name": "Day1",
                                         "request": REQUEST, "route": ROUTE}).json()
    edited = dict(ROUTE, stop_place_ids=[2, 1], total_distance_text="1.5 公里")
    replaced = routes.patch(f"/routes/{saved['id']}", json={"request": REQUEST, "route": edited}).json()
    assert replaced["route"]["stop_place_ids"] == [2, 1]
    assert (replaced["folder"], replaced["name"]) == ("宜蘭遊", "Day1")
    assert len(routes.get("/routes").json()) == 1      # 是取代，不是多存一份


# ---------- 從地圖直接收藏（連鎖店的其他分店） ----------

def test_save_branch_directly_from_map(client):
    body = {"name": "小小麥 竹北店", "address": "新竹縣竹北市光明六路東一段200號",
            "category": "餐廳", "lat": 24.8237, "lng": 121.0234}
    first = client.post("/places", json=body).json()
    assert first["status"] == "saved"
    place = first["place"]
    assert (place["name"], place["category"], place["geo_status"]) == ("小小麥 竹北店", "餐廳", "manual")
    assert (place["lat"], place["lng"]) == (24.8237, 121.0234)          # 座標直接用地圖的，不用再查
    # 不會被當成「AI 還沒判斷」或「待確認」
    assert client.get("/items", params={"pending": True}).json() == []
    assert client.get("/items", params={"needs_input": True}).json() == []

    # 同一家（同名、很近）再收藏一次 → 不重複
    again = client.post("/places", json=dict(body, lat=24.8238)).json()
    assert again["status"] == "already_saved" and again["place"]["id"] == place["id"]
    # 同名但在別的地方（另一間分店）→ 可以收藏
    other = client.post("/places", json=dict(body, lat=24.80, lng=120.97)).json()
    assert other["status"] == "saved"


def test_save_from_map_rejects_unknown_category(client):
    bad = client.post("/places", json={"name": "某店", "category": "亂寫", "lat": 24.8, "lng": 120.9})
    assert bad.status_code == 422


@pytest.mark.parametrize("name,core", [
    ("飴棠 黑糖·豆花·仙草·鮮奶凍-光復店", "飴棠"),
    ("飴棠", "飴棠"),
    ("小小麥巨城店", "小小麥"),
    ("小小麥 竹北店", "小小麥"),
    ("Harbor Coffee", "harbor"),
    ("新竹 鄭記肉圓", "鄭記肉圓"),
])
def test_brand_core(name, core):
    assert backend._brand_core(name) == core


def test_same_branch_with_different_name_is_not_saved_twice(client):
    """IG 存的是「飴棠 黑糖…-光復店」，地圖上叫「飴棠」：同一個位置就是同一間，不重複"""
    first = share(client, "https://www.instagram.com/reel/YT1/")
    client.post(f"/items/{first['id']}/places", json={"ai_status": "ok", "places": [
        {"name": "飴棠 黑糖·豆花·仙草·鮮奶凍-光復店", "category": "其他", "lat": 24.7838, "lng": 120.9927}]})
    again = client.post("/places", json={"name": "飴棠", "category": "其他", "lat": 24.78381, "lng": 120.99271}).json()
    assert again["status"] == "already_saved"


def test_custom_start_is_included_in_google_maps_link(client):
    """自己選的起點（例如新竹火車站）要帶進 Google Maps 連結；真的目前位置不帶（用手機定位）"""
    places = client.get("/api/places").json()
    ids = [p["id"] for p in places if p["selectable"]][:2]
    body = {"start": {"type": "current_location", "latitude": 24.8016, "longitude": 120.9716, "name": "新竹火車站"},
            "end": {"type": "auto"}, "place_ids": ids, "optimize": True}
    url = client.post("/api/routes/plan", json=body).json()["google_maps_links"][0]["url"]
    assert "origin=24.8016%2C120.9716" in url
    del body["start"]["name"]
    url = client.post("/api/routes/plan", json=body).json()["google_maps_links"][0]["url"]
    assert "origin=" not in url


def test_rename_route_folder(routes):
    for name in ("Day1", "Day2"):
        routes.post("/routes", json={"folder": "宜蘭遊", "name": name, "request": REQUEST, "route": ROUTE})
    routes.post("/routes", json={"folder": "新竹", "name": "下午", "request": REQUEST, "route": ROUTE})

    renamed = routes.post("/routes/folders/rename", json={"old": "宜蘭遊", "new": "宜蘭三天兩夜"}).json()
    assert renamed == {"folder": "宜蘭三天兩夜", "count": 2}          # 類別裡的路線全部一起改
    assert {f["folder"] for f in routes.get("/routes/folders").json()} == {"宜蘭三天兩夜", "新竹"}

    # 改成已經有的類別 → 合併
    routes.post("/routes/folders/rename", json={"old": "新竹", "new": "宜蘭三天兩夜"})
    assert routes.get("/routes/folders").json() == [{"folder": "宜蘭三天兩夜", "count": 3}]
    assert routes.post("/routes/folders/rename", json={"old": "不存在", "new": "x"}).status_code == 404


def test_delete_route_folder(routes, client):
    for name in ("Day1", "Day2"):
        routes.post("/routes", json={"folder": "宜蘭遊", "name": name, "request": REQUEST, "route": ROUTE})
    routes.post("/routes", json={"folder": "新竹", "name": "下午", "request": REQUEST, "route": ROUTE})
    places_before = client.get("/places").json()

    deleted = routes.post("/routes/folders/delete", json={"folder": "宜蘭遊"}).json()
    assert deleted == {"status": "deleted", "count": 2}            # 類別裡的路線一起刪
    assert routes.get("/routes/folders").json() == [{"folder": "新竹", "count": 1}]
    assert client.get("/places").json() == places_before          # 收藏的地點不受影響
    assert routes.post("/routes/folders/delete", json={"folder": "宜蘭遊"}).status_code == 404


# ---------- 旅遊紀錄的照片 ----------

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 100   # 假的 JPEG（開頭對就好）


def new_place(client):
    body = {"name": "照片測試店", "category": "咖啡廳", "lat": 24.8, "lng": 120.97}
    return client.post("/places", json=body).json()["place"]["id"]


def upload(client, place_id, data=JPEG):
    return client.post(f"/places/{place_id}/journal-photos", content=data,
                       headers={"Content-Type": "image/jpeg"})


def test_journal_photo_upload_list_read_delete(client):
    place_id = new_place(client)
    assert client.get(f"/places/{place_id}/journal-photos").json() == []

    photo_id = upload(client, place_id).json()["id"]
    photos = client.get(f"/places/{place_id}/journal-photos").json()
    assert [p["id"] for p in photos] == [photo_id]

    image = client.get(f"/places/{place_id}/journal-photos/{photo_id}")
    assert image.status_code == 200 and image.content == JPEG

    assert client.delete(f"/places/{place_id}/journal-photos/{photo_id}").status_code == 200
    assert client.get(f"/places/{place_id}/journal-photos").json() == []
    assert client.get(f"/places/{place_id}/journal-photos/{photo_id}").status_code == 404


def test_journal_photo_rejects_bad_uploads(client):
    place_id = new_place(client)
    assert upload(client, place_id, b"").status_code == 400
    assert upload(client, place_id, b"GIF89a....").status_code == 415           # 不是 JPEG
    assert upload(client, place_id, b"\xff\xd8" + b"0" * (10 * 1024 * 1024)).status_code == 413
    assert upload(client, 999999).status_code == 404                            # 沒有這家店
    assert client.get(f"/places/{place_id}/journal-photos/..%2F..%2Fplaces").status_code == 404


def test_journal_photos_max_eight_per_place(client):
    place_id = new_place(client)
    for _ in range(8):
        assert upload(client, place_id).status_code == 201
    assert upload(client, place_id).status_code == 409


def test_deleting_place_removes_its_journal_photos(client):
    place_id = new_place(client)
    upload(client, place_id)
    folder = backend.journal_dir(place_id)
    assert folder.exists()
    client.delete(f"/places/{place_id}")
    assert not folder.exists()


def test_cover_falls_back_to_own_journal_photo(client):
    place_id = new_place(client)                       # 手動新增，沒有貼文封面
    assert client.get(f"/places/{place_id}/photo").status_code == 404
    photo_id = upload(client, place_id).json()["id"]
    cover = client.get(f"/places/{place_id}/photo")
    assert cover.status_code == 200 and cover.content == JPEG
    assert client.get(f"/places/{place_id}/photo", params={"own_only": True}).content == JPEG
    client.delete(f"/places/{place_id}/journal-photos/{photo_id}")
    assert client.get(f"/places/{place_id}/photo").status_code == 404
