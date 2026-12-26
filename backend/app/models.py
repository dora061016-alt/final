"""資料格式。

分成兩種：
1. 資料表（Category、Place）：跟組員約定的格式，欄位名稱與資料庫相同。
2. API 的輸入與輸出（PlanRequest、RouteOut…）：跟 iOS App 溝通用。
演算法內部用的資料在 domain.py。
"""

from __future__ import annotations

from typing import Annotated, Literal, Optional, Union

from pydantic import BaseModel, Field

from .domain import Point


# ---------------------------------------------------------------------------
# 資料表（跟組員約定的格式）
# ---------------------------------------------------------------------------

class Category(BaseModel):
    """分類表：6 個固定分類，定義在 config.py（AI 分類只會選這 6 個）"""
    id: int
    name: str
    color: str = Field(description='顏色，例如 "#E4572E"')


class Place(BaseModel):
    """店家表：座標由黃子瑄的後端用店名查詢後填入，可能是空值"""
    id: int
    name: str
    category_id: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    area: Optional[str] = Field(default=None, description="地區，例如「新竹市東區」（AI 從貼文抓的或使用者填的）")
    source_url: Optional[str] = None
    opening_hours: Optional[str] = Field(default=None, description="營業時間（AI 從貼文抓的），例如「11:30–21:00｜週一公休」")

    @property
    def has_coordinate(self) -> bool:
        return self.latitude is not None and self.longitude is not None


    def to_point(self) -> Point:
        """轉成演算法用的 Point"""
        if not self.has_coordinate:
            raise ValueError(f"{self.name} 沒有座標")
        return Point(id=f"place-{self.id}", name=self.name,
                     latitude=self.latitude, longitude=self.longitude,
                     category_id=self.category_id, place_id=self.id)


# ---------------------------------------------------------------------------
# API 輸入：規劃路線的請求
# ---------------------------------------------------------------------------

class CurrentLocationStart(BaseModel):
    """從某個座標出發：目前位置，或使用者自己選的任意地點（給 name，例如「新竹火車站」）"""
    type: Literal["current_location"]
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    name: Optional[str] = Field(default=None, max_length=60, description="起點名稱；沒給就是「目前位置」")


class PlaceStart(BaseModel):
    type: Literal["place"]
    place_id: int


class AutoEnd(BaseModel):
    """不指定終點，由演算法決定最後一站"""
    type: Literal["auto"]


class ReturnToStartEnd(BaseModel):
    """回到起點（環狀路線）"""
    type: Literal["return_to_start"]


class PlaceEnd(BaseModel):
    """指定某個地點當終點"""
    type: Literal["place"]
    place_id: int


StartOption = Annotated[Union[CurrentLocationStart, PlaceStart], Field(discriminator="type")]
EndOption = Annotated[Union[AutoEnd, ReturnToStartEnd, PlaceEnd], Field(discriminator="type")]


class PlanRequest(BaseModel):
    start: StartOption
    end: EndOption = AutoEnd(type="auto")
    place_ids: list[int] = Field(description="要去的地點 id")
    optimize: bool = Field(
        default=True,
        description="true：自動排出最短順序；false：照 place_ids 的順序（使用者手動拖曳後使用）",
    )


# ---------------------------------------------------------------------------
# API 輸出
# ---------------------------------------------------------------------------

class PlaceOut(Place):
    """給 App 顯示用的店家資料（多了顏色、能不能選等欄位）"""
    category_name: str
    color: str
    selectable: bool
    note: Optional[str] = Field(default=None, description="例如「尚無座標，無法加入路線」")


class RoutePointOut(BaseModel):
    id: str
    name: str
    latitude: float
    longitude: float
    kind: Literal["start", "stop", "end"]
    label: str = Field(description="地圖與清單上的標示：起、1、2…、終")
    color: str
    place_id: Optional[int] = None
    distance_from_previous: Optional[float] = Field(default=None, description="公尺")
    distance_text: Optional[str] = None
    navigation_url: Optional[str] = Field(default=None, description="從目前位置導航到這一站")
    show_on_map: bool = True


class MapLink(BaseModel):
    title: str
    url: str


class RouteOut(BaseModel):
    points: list[RoutePointOut]
    stop_place_ids: list[int] = Field(description="停留點的順序，手動調整後送回來重新計算")
    stop_count: int
    total_distance: float
    total_distance_text: str
    google_maps_links: list[MapLink]
    notes: list[str] = Field(default_factory=list)


class AppConfig(BaseModel):
    max_places: int
    max_waypoints_per_link: int


class PlaceSearchOut(PlaceOut):
    """搜尋結果：多了分數和「為什麼找到這家」"""
    score: float = Field(description="越高越相關，結果已經照這個排好")
    match_reason: str = Field(description="例如「貼文提到「刺身」（和「生魚片」相關）」")
