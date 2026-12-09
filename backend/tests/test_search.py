"""搜尋：店名、分類、地址、貼文內文、相關詞"""

from fastapi.testclient import TestClient

from app.main import app
from app.search import SearchDoc, expand, search, split_post_by_place

client = TestClient(app)


def find(q):
    res = client.get("/api/places/search", params={"q": q})
    assert res.status_code == 200
    return res.json()


def test_sashimi_finds_fishing_harbor_through_post_text():
    results = find("生魚片")
    assert results[0]["name"] == "南寮漁港"
    assert "生魚片" in results[0]["match_reason"]        # 說明和生魚片相關（店名有漁港／貼文有刺身）


def test_related_word_in_post_only():
    # 「海鮮丼」只出現在南寮漁港的貼文裡
    results = find("海鮮丼")
    assert [p["name"] for p in results] == ["南寮漁港"]
    assert results[0]["match_reason"].startswith("貼文提到「海鮮丼」")


def test_name_match_ranks_above_post_match():
    names = [p["name"] for p in find("咖啡")]
    assert set(names[:2]) == {"轉角咖啡", "山腳咖啡"}


def test_post_text_is_searched():
    assert [p["name"] for p in find("豚骨")] == ["小巷拉麵"]
    assert [p["name"] for p in find("檸檬塔")] == ["轉角咖啡"]


def test_all_keywords_must_match():
    assert [p["name"] for p in find("咖啡 護城河")] == ["轉角咖啡"]
    assert find("咖啡 南寮") == []


def test_fullwidth_case_and_tai_variants():
    assert find("ＣＯＦＦＥＥ")[0]["name"] in {"轉角咖啡", "山腳咖啡"}
    assert find("新竹市東區")      # 地址
    assert find("新竹市東區") == find("新竹市東區".replace("台", "臺"))


def test_results_keep_place_fields():
    harbor = find("海鮮")[0]
    assert harbor["selectable"] is True
    assert harbor["color"] and harbor["category_name"] == "戶外自然"
    assert harbor["score"] > 0


def test_empty_query_returns_nothing():
    assert find("   ") == []


def test_expand_gives_lower_weight_to_related_words():
    weights = dict(expand("生魚片"))
    assert weights["生魚片"] == 1.0
    assert weights["刺身"] > weights["漁港"] > 0


def test_multi_shop_post_is_split_per_shop():
    post = "週末兩家\nA 拉麵\n湯頭濃\nB 海鮮丼\n生魚片很厚"
    parts = split_post_by_place(post, {1: "A 拉麵", 2: "B 海鮮丼"})
    assert "生魚片" not in parts[1]
    assert "生魚片" in parts[2]
    docs = [SearchDoc(i, n, post=parts[i]) for i, n in {1: "A 拉麵", 2: "B 海鮮丼"}.items()]
    assert [h.place_id for h in search(docs, "生魚片")] == [2]


def test_pasta_does_not_match_gelato_or_espresso():
    """「義大利麵」不能因為「義式冰淇淋」「義式咖啡」就找到"""
    from app.search import expand as expand_terms
    terms = {term for term, _ in expand_terms("義大利麵")}
    assert "義式" not in terms
    assert {"白醬", "燉飯", "披薩"} <= terms
