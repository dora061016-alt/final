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
