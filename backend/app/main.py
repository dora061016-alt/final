"""API 入口。

啟動：uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
測試頁面：http://127.0.0.1:8000/docs （可以直接在瀏覽器裡試每個 API）
"""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse

from .models import AppConfig, Category, PlaceOut, PlanRequest, RouteOut
from .repository import MockPlaceRepository
from .service import RouteService, RoutePlanningError

app = FastAPI(title="收藏 App：路線規劃 API", version="0.1.0")

# 之後換成真資料：RouteService(組員寫的 Repository())
_service = RouteService(MockPlaceRepository())


def get_service() -> RouteService:
    return _service


@app.exception_handler(RoutePlanningError)
async def handle_planning_error(_: Request, exc: RoutePlanningError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.get("/api/config", response_model=AppConfig, summary="設定值（地點上限等）")
def get_config(service: RouteService = Depends(get_service)):
    return service.get_config()


@app.get("/api/categories", response_model=list[Category], summary="所有分類")
def list_categories(service: RouteService = Depends(get_service)):
    return service.list_categories()


@app.get("/api/places", response_model=list[PlaceOut], summary="店家清單（可依分類篩選）")
def list_places(
    category_ids: Optional[list[int]] = Query(default=None, description="例如 ?category_ids=1&category_ids=2"),
    service: RouteService = Depends(get_service),
):
    return service.list_places(category_ids)


@app.post("/api/routes/plan", response_model=RouteOut, summary="規劃路線")
def plan_route(request: PlanRequest, service: RouteService = Depends(get_service)):
    return service.plan(request)
