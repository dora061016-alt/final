"""
更正介面的 API(FastAPI)。黃子瑄可以把這些路由併進後端,或用 include_router 掛上去。

本機試跑(在專案最外層 final/ 執行;Mac 把 py 換成 python3):
    py -m uvicorn api:app --reload --app-dir ai
然後打開 http://127.0.0.1:8000/docs 可以直接在網頁上測試每個 API。

API 一覽:
    GET    /review                                 待確認清單
    GET    /posts/{post_id}                        一篇貼文的處理結果
    POST   /posts/{post_id}/places/{i}/confirm     確認無誤
    PATCH  /posts/{post_id}/places/{i}             修改(只送有改的欄位)
    DELETE /posts/{post_id}/places/{i}             刪除(AI 抓錯)
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, FastAPI, HTTPException
from pydantic import BaseModel

import corrections

router = APIRouter()


class LocationIn(BaseModel):
    lat: float
    lng: float
    formatted_address: Optional[str] = None


class CorrectionIn(BaseModel):
    """只放有改的欄位,沒改的不要送。"""
    name: Optional[str] = None
    branch: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[list[str]] = None
    location: Optional[LocationIn] = None


def _call(fn, *args):
    try:
        return fn(*args)
    except corrections.NotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/review")
def get_review_list():
    return corrections.list_needs_review()


@router.get("/posts/{post_id}")
def get_post(post_id: str):
    return _call(corrections.load_post, post_id)


@router.post("/posts/{post_id}/places/{index}/confirm")
def confirm(post_id: str, index: int):
    return _call(corrections.confirm_place, post_id, index)


@router.patch("/posts/{post_id}/places/{index}")
def correct(post_id: str, index: int, body: CorrectionIn):
    changes = body.model_dump(exclude_unset=True)
    return _call(corrections.correct_place, post_id, index, changes)


@router.delete("/posts/{post_id}/places/{index}")
def remove(post_id: str, index: int):
    return _call(corrections.remove_place, post_id, index)


app = FastAPI(title="Place Categorization API")
app.include_router(router)
