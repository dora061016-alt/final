"""語意搜尋：不連 Google，用假的向量測「比平均高才算相關」和快取"""

from app import semantic
from app.search import SearchDoc


def _fake_vectors(texts, task, key):
    # 文字裡有「甜」→ 偏向第一個方向；其他店都差不多
    return [[1.0, 0.1] if "甜" in t else [0.6, 0.8] for t in texts]


def test_similar_picks_clearly_closer_places(tmp_path, monkeypatch):
    monkeypatch.setattr(semantic, "api_key", lambda: "test")
    calls = []
    monkeypatch.setattr(semantic, "_embed", lambda t, task, k: calls.append(len(t)) or _fake_vectors(t, task, k))
    docs = [SearchDoc(1, "豆花店", post="很甜")] + [SearchDoc(i, f"店{i}") for i in range(2, 8)]

    hits = semantic.similar(docs, "甜的", tmp_path / "e.db")
    assert [h.place_id for h in hits] == [1]
    assert hits[0].reason == "意思相近"

    # 關鍵字已經找到的店不再重複
    assert semantic.similar(docs, "甜的", tmp_path / "e.db", exclude={1}) == []
    # 第二次全部從快取拿，不再問 Google
    assert calls == [7, 1]


def test_no_key_or_error_returns_empty(tmp_path, monkeypatch):
    docs = [SearchDoc(i, f"店{i}") for i in range(6)]
    monkeypatch.setattr(semantic, "api_key", lambda: None)
    assert semantic.similar(docs, "拉麵", tmp_path / "e.db") == []

    def boom(*args):
        raise OSError("連不到")
    monkeypatch.setattr(semantic, "api_key", lambda: "test")
    monkeypatch.setattr(semantic, "_embed", boom)
    assert semantic.similar(docs, "拉麵", tmp_path / "e.db") == []
