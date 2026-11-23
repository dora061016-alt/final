"""路線規劃 API。

兩種用法（店家資料都來自黃子瑄的後端）：

1. 正式使用：只開一個伺服器（port 8000）
   finalproject1.py 啟動時會把這裡的路由掛上去，直接讀 places.db：
       py -m uvicorn finalproject1:app --reload --app-dir backend        （Mac：python3）

2. 單獨開路線規劃（port 8001），透過 HTTP 去 8000 拿店家：
       cd backend
       py -m uvicorn app.main:app --reload --port 8001
   要先開黃子瑄的 finalproject1.py。想用假資料：先設定環境變數 PLACES_SOURCE=mock 再啟動。
   測試頁面：http://127.0.0.1:8001/docs
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse

from .models import AppConfig, Category, PlaceOut, PlaceSearchOut, PlanRequest, RouteOut
from .repository import PlaceRepository, PlacesUnavailableError, make_repository
from .service import RouteService, RoutePlanningError

router = APIRouter()

_service = RouteService(make_repository())


def use_repository(repository: PlaceRepository) -> None:
    """換資料來源（finalproject1.py 會換成 SQLitePlaceRepository）"""
    global _service
    _service = RouteService(repository)


def get_service() -> RouteService:
    return _service


async def handle_planning_error(_: Request, exc: RoutePlanningError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


async def handle_places_unavailable(_: Request, exc: PlacesUnavailableError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@router.get("/api/config", response_model=AppConfig, summary="設定值（地點上限等）")
def get_config(service: RouteService = Depends(get_service)):
    return service.get_config()


@router.get("/api/categories", response_model=list[Category], summary="所有分類")
def list_categories(service: RouteService = Depends(get_service)):
    return service.list_categories()


@router.get("/api/places", response_model=list[PlaceOut], summary="店家清單（可依分類篩選）")
def list_places(
    category_ids: Optional[list[int]] = Query(default=None, description="例如 ?category_ids=1&category_ids=2"),
    service: RouteService = Depends(get_service),
):
    return service.list_places(category_ids)


@router.get("/api/places/search", response_model=list[PlaceSearchOut], summary="搜尋店家（店名、地址、分類、貼文內文、相關詞）")
def search_places(
    q: str = Query(description="關鍵字，用空白分開代表都要符合，例如「生魚片」或「咖啡 大安」"),
    service: RouteService = Depends(get_service),
):
    return service.search_places(q)


@router.post("/api/routes/plan", response_model=RouteOut, summary="規劃路線")
def plan_route(request: PlanRequest, service: RouteService = Depends(get_service)):
    return service.plan(request)


def install(app: FastAPI) -> None:
    """把路線規劃的 API 掛到某個 FastAPI app 上"""
    app.include_router(router)
    app.add_exception_handler(RoutePlanningError, handle_planning_error)
    app.add_exception_handler(PlacesUnavailableError, handle_places_unavailable)


# 單獨開 8001 與 tests/ 用
app = FastAPI(title="收藏 App：路線規劃 API", version="0.1.0")
install(app)
