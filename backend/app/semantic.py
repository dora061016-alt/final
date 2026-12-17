"""語意搜尋：用 Google Gemini 的 embedding，把「意思相近」但字面不一樣的店也找出來。

例如搜「約會」→ 貼文寫「氣氛浪漫、適合兩個人」的店；搜「日式」→ 拉麵、壽司店。

做法：
1. 每家店的文字（店名、分類、地址、貼文）→ 一串數字（向量），算一次就存起來（embeddings.db）
2. 搜尋詞也轉成向量，跟每家店比「方向有多接近」（cosine 相似度）
3. 夠接近的店，排在關鍵字搜尋結果的後面，原因寫「意思相近」

金鑰：環境變數 GEMINI_API_KEY，沒有的話讀 backend/.env（不會上傳到 GitHub）。
沒有金鑰、連不到 Google、額度用完 → 只用原本的關鍵字搜尋，不會壞掉。
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
import urllib.request
from pathlib import Path
from typing import Iterable, Optional

from .search import SearchDoc, SearchHit

MODEL = "gemini-embedding-001"
DIMENSIONS = 768
API = "https://generativelanguage.googleapis.com/v1beta/models/" + MODEL
# 門檻：比「所有店的平均相似度」高出多少才算相關。
# Gemini 的分數都擠在 0.6～0.7，固定門檻分不出來；跟平均比才看得出哪幾家特別接近。
# 0.028 是用真實資料試出來的：「甜的」→ 飴棠、「古蹟」→ 東門城、城隍廟會中，「生魚片」不會亂抓。
MARGIN = 0.028
# 店太少時平均不準，不做語意搜尋
MIN_DOCS = 5
# 最多補幾家「意思相近」的店
MAX_RESULTS = 8
# 貼文只取前面一段，太長的部分通常是 hashtag
POST_LIMIT = 600

_BACKEND_DIR = Path(__file__).resolve().parent.parent


def api_key() -> Optional[str]:
    """環境變數優先（設成空字串＝關掉，測試用）；沒有的話讀 backend/.env"""
    if "GEMINI_API_KEY" in os.environ:
        return os.environ["GEMINI_API_KEY"].strip() or None
    env_file = _BACKEND_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY":
                return value.strip().strip('"').strip("'") or None
    return None


def cache_path() -> Path:
    """向量快取放在資料庫旁邊（*.db 不會上傳到 GitHub）"""
    db = os.environ.get("PLACES_DB")
    return (Path(db).with_name("embeddings.db") if db else _BACKEND_DIR / "embeddings.db")


def doc_text(doc: SearchDoc) -> str:
    parts = [doc.name, doc.category, doc.location, (doc.post or "")[:POST_LIMIT]]
    return "\n".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# 向量快取：同樣的文字不用再問一次 Google
# ---------------------------------------------------------------------------

class _Cache:
    def __init__(self, path: Path):
        self.path = path
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE IF NOT EXISTS vectors (key TEXT PRIMARY KEY, vec TEXT NOT NULL)")
        conn.commit()
        conn.close()

    @staticmethod
    def key(task: str, text: str) -> str:
        return hashlib.sha256(f"{MODEL}|{DIMENSIONS}|{task}|{text}".encode()).hexdigest()

    def get_many(self, keys: list[str]) -> dict[str, list[float]]:
        if not keys:
            return {}
        conn = sqlite3.connect(self.path)
        try:
            found: dict[str, list[float]] = {}
            for i in range(0, len(keys), 500):
                chunk = keys[i:i + 500]
                rows = conn.execute(
                    f"SELECT key, vec FROM vectors WHERE key IN ({','.join('?' * len(chunk))})", chunk).fetchall()
                found.update({k: json.loads(v) for k, v in rows})
            return found
        finally:
            conn.close()

    def put_many(self, items: dict[str, list[float]]) -> None:
        if not items:
            return
        conn = sqlite3.connect(self.path)
        try:
            conn.executemany("INSERT OR REPLACE INTO vectors (key, vec) VALUES (?, ?)",
                             [(k, json.dumps(v)) for k, v in items.items()])
            conn.commit()
        finally:
            conn.close()


def _post(url: str, body: dict, key: str) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(request, timeout=15) as resp:
        return json.loads(resp.read())


def _embed(texts: list[str], task: str, key: str) -> list[list[float]]:
    """一次最多 100 筆（Google 的限制）"""
    vectors: list[list[float]] = []
    for i in range(0, len(texts), 100):
        batch = texts[i:i + 100]
        body = {"requests": [{
            "model": f"models/{MODEL}",
            "content": {"parts": [{"text": t}]},
            "taskType": task,
            "outputDimensionality": DIMENSIONS,
        } for t in batch]}
        result = _post(f"{API}:batchEmbedContents", body, key)
        vectors.extend(e["values"] for e in result["embeddings"])
    return vectors


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def similar(docs: Iterable[SearchDoc], query: str, cache_path: Path,
            exclude: set[int] = frozenset()) -> list[SearchHit]:
    """意思跟 query 相近的店（不含 exclude）；任何錯誤都回傳空的"""
    key = api_key()
    query = query.strip()
    if not key or not query:
        return []
    try:
        cache = _Cache(cache_path)
        docs = list(docs)
        if len(docs) < MIN_DOCS:
            return []
        texts = {d.place_id: doc_text(d) for d in docs}

        wanted = {"q": cache.key("RETRIEVAL_QUERY", query)}
        wanted.update({str(pid): cache.key("RETRIEVAL_DOCUMENT", t) for pid, t in texts.items()})
        cached = cache.get_many(list(wanted.values()))

        # 還沒算過的才問 Google
        new: dict[str, list[float]] = {}
        missing_docs = [(pid, t) for pid, t in texts.items() if wanted[str(pid)] not in cached]
        if missing_docs:
            vecs = _embed([t for _, t in missing_docs], "RETRIEVAL_DOCUMENT", key)
            new.update({wanted[str(pid)]: v for (pid, _), v in zip(missing_docs, vecs)})
        if wanted["q"] not in cached:
            new[wanted["q"]] = _embed([query], "RETRIEVAL_QUERY", key)[0]
        cache.put_many(new)
        cached.update(new)

        q_vec = cached[wanted["q"]]
        scored = [(_cosine(q_vec, cached[wanted[str(d.place_id)]]), d.place_id) for d in docs]
        average = sum(s for s, _ in scored) / len(scored)   # 平均用全部的店算（含關鍵字已經找到的）
        scored = [(s, pid) for s, pid in scored if s >= average + MARGIN and pid not in exclude]
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [SearchHit(pid, round(s, 3), "意思相近")
                for s, pid in scored[:MAX_RESULTS]]
    except Exception:
        return []
