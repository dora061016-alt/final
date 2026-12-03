"""從貼文抓營業時間"""

import pytest

from catogorization import extract_opening_hours, extract_places_rules
from worker import to_backend_place


@pytest.mark.parametrize("text, expected", [
    # 有標記
    ("⏰ 營業時間：11:30-21:00", "11:30–21:00"),
    ("🕒 11:00～20:00", "11:00–20:00"),
    ("營業時間 | 11:30 - 14:30、17:30 - 21:00", "11:30–14:30、17:30–21:00"),
    ("Opening hours: 09:00-17:00", "09:00–17:00"),
    ("⏰ 24小時營業", "24小時營業"),
    # 全形數字、冒號
    ("營業時間：１１：３０～２１：００", "11:30–21:00"),
    # 沒有標記，但有時間範圍
    ("週二至週日 12:00-22:00", "週二至週日 12:00–22:00"),
    ("18:00-翌日02:00", "18:00–翌日02:00"),
    # 營業時間 + 公休
    ("⏰ 11:30-21:00\n🚫 週一公休", "11:30–21:00｜週一公休"),
    ("營業時間：10:00-18:00\n公休：週二、三", "10:00–18:00｜公休:週二、三"),
    ("不定休，出發前看IG", "不定休"),
    ("全年無休", "全年無休"),
    # 公休寫在同一行，不重複
    ("⏰ 11:00-20:00 週一公休", "11:00–20:00 週一公休"),
])
def test_extract_opening_hours(text, expected):
    assert extract_opening_hours(text) == expected


@pytest.mark.parametrize("text", [
    "今天終於吃到了，排隊排了 30 分鐘",
    "🎉 期間限定 3/21-3/31",           # 日期範圍不是營業時間
    "時間有限，快去！",
    "",
])
def test_no_opening_hours(text):
    assert extract_opening_hours(text) == ""


def test_single_place_post():
    caption = ("@wagyuclub_bydanny\nWAGYU CLUB 和牛俱樂部 忠孝店\n和牛燒肉超好吃\n"
               "📍台北市大安區忠孝東路四段170巷6弄20號\n⏰ 11:30-14:30、17:30-22:00\n週一公休")
    place = extract_places_rules({"caption": caption}).places[0]
    assert place.opening_hours == "11:30–14:30、17:30–22:00｜週一公休"


def test_multi_place_post_keeps_hours_per_shop():
    caption = ("新竹兩家必吃\n"
               "🔎 小巷拉麵\n📍新竹市北區中山路10號\n⏰ 11:00-14:00\n"
               "🔎 轉角咖啡\n📍新竹市東區東門街5號\n⏰ 13:00-19:00\n週三公休")
    places = {p.name: p for p in extract_places_rules({"caption": caption}).places}
    assert places["小巷拉麵"].opening_hours == "11:00–14:00"
    assert places["轉角咖啡"].opening_hours == "13:00–19:00｜週三公休"


def test_post_without_hours_gives_empty_string():
    place = extract_places_rules({"caption": "🔎 好滴咖啡\n📍台北市信義區松仁路1號\n拿鐵很好喝"}).places[0]
    assert place.opening_hours == ""


def test_worker_sends_hours_only_when_found():
    caption = "🔎 好滴咖啡\n📍台北市信義區松仁路1號\n⏰ 08:00-17:00"
    with_hours = extract_places_rules({"caption": caption}).places[0]
    assert to_backend_place(with_hours)["opening_hours"] == "08:00–17:00"
    without = extract_places_rules({"caption": "🔎 好滴咖啡\n📍台北市信義區松仁路1號"}).places[0]
    assert "opening_hours" not in to_backend_place(without)
