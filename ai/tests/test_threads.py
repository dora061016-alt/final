"""Threads 貼文：預覽格式跟 IG 不同，但分類規則共用"""

from catogorization import ADDRESS_RE, extract_places_rules
from worker import classify_item, item_to_post

THREADS_ITEM = {
    "id": 1,
    "url": "https://www.threads.com/@jack_food_diary/post/Dgm0UCYAfvt",
    "text": None,
    "page_title": "傑克｜竹北美食 / 新竹美食 / 全台住宿開箱 (@jack_food_diary) on Threads",
    "page_description": (
        "📍新竹市·東區\n#maruen丸円銅鑼燒\n幾個月前剛開幕的新竹銅鑼燒\n"
        "他們家銅鑼燒內餡超級飽滿\n·\n🏠地址：新竹市東區育賢里民族路33-49號\n"
        "⏰營業時間：六日12:00-18:30\n☎️電話：0955-906-236\n·\n#新竹美食 #新竹下午茶 #新竹甜點"
    ),
    "created_at": "2020-01-01T00:00:00",
}


def test_threads_post_end_to_end():
    assert classify_item(THREADS_ITEM) == [{
        "name": "maruen丸円銅鑼燒",
        "category": "咖啡廳",
        "area": "新竹市東區",
        "address": "新竹市東區育賢里民族路33-49號",
        "opening_hours": "六日12:00–18:30",
    }]


def test_threads_title_is_dropped():
    # 標題只有帳號名稱，不能拿來猜店名或分類
    assert item_to_post(THREADS_ITEM)["title"] == ""


def test_pin_with_only_area_is_not_a_shop_name():
    place = extract_places_rules({"caption": "📍台北市·大安區\n🔎 好滴咖啡\n📍台北市大安區復興南路1號"}).places
    assert [p.name for p in place] == ["好滴咖啡"]


def test_pin_with_shop_name_still_works():
    place = extract_places_rules({"caption": "📍好滴咖啡\n台北市大安區復興南路一段1號"}).places
    assert place[0].name == "好滴咖啡"


def test_house_number_with_dash():
    assert ADDRESS_RE.search("新竹市東區民族路33-49號").group(0) == "新竹市東區民族路33-49號"
    assert ADDRESS_RE.search("台北市中山區南京東路12之1號").group(0) == "台北市中山區南京東路12之1號"
