"""假資料：新竹市區（清大附近）的地點。

景點是真實地名、座標為概略值；餐廳、咖啡廳、甜點店是虛構的店名。
「IG 神秘甜點店」故意不給座標，用來測試「沒有座標不能加入路線」的情況。
格式與資料表相同，組員可以照這個格式提供真資料。
"""

from .config import CATEGORIES

# 分類用 config.py 的 6 個固定分類；甜點、下午茶依 AI 的規則歸在「咖啡廳」
MOCK_CATEGORIES = CATEGORIES

MOCK_PLACES = [
    {"id": 1, "name": "小巷拉麵", "category_id": 1, "latitude": 24.8040, "longitude": 120.9668,
     "address": "新竹市北區（城隍廟附近）", "source_url": "https://www.instagram.com/p/mock1"},
    {"id": 2, "name": "竹塹牛肉麵", "category_id": 1, "latitude": 24.8012, "longitude": 120.9722,
     "address": "新竹市東區（東門城附近）", "source_url": "https://www.threads.net/@mock/post/2"},
    {"id": 3, "name": "光復路早午餐", "category_id": 1, "latitude": 24.7930, "longitude": 120.9930,
     "address": "新竹市東區光復路"},
    {"id": 4, "name": "轉角咖啡", "category_id": 2, "latitude": 24.8025, "longitude": 120.9705,
     "address": "新竹市東區（護城河旁）", "source_url": "https://www.instagram.com/p/mock4",
     "opening_hours": "13:00–19:00｜週三公休"},
    {"id": 5, "name": "山腳咖啡", "category_id": 2, "latitude": 24.7955, "longitude": 120.9830,
     "address": "新竹市東區（十八尖山下）"},
    {"id": 6, "name": "新竹城隍廟", "category_id": 3, "latitude": 24.8044, "longitude": 120.9655,
     "address": "新竹市北區中山路"},
    {"id": 7, "name": "東門城", "category_id": 3, "latitude": 24.8016, "longitude": 120.9714,
     "address": "新竹市東區東門街"},
    {"id": 8, "name": "十八尖山", "category_id": 4, "latitude": 24.7948, "longitude": 120.9822,
     "address": "新竹市東區寶山路"},
    {"id": 9, "name": "南寮漁港", "category_id": 4, "latitude": 24.8486, "longitude": 120.9264,
     "address": "新竹市北區南寮", "source_url": "https://www.instagram.com/p/mock9"},
    {"id": 10, "name": "國立清華大學", "category_id": 3, "latitude": 24.7961, "longitude": 120.9967,
     "address": "新竹市東區光復路二段"},
    {"id": 11, "name": "古早味雪花冰", "category_id": 2, "latitude": 24.8035, "longitude": 120.9690,
     "address": "新竹市北區", "source_url": "https://www.threads.net/@mock/post/11"},
    {"id": 12, "name": "巨城購物中心", "category_id": 5, "latitude": 24.8095, "longitude": 120.9750,
     "address": "新竹市東區中央路"},
    {"id": 13, "name": "IG 神秘甜點店", "category_id": 2, "latitude": None, "longitude": None,
     "source_url": "https://www.instagram.com/p/mock13"},
]

# 假的貼文內文（測試搜尋用）：搜尋除了店名，也會看貼文寫了什麼
MOCK_POSTS = {
    1: "巷子裡的豚骨拉麵，湯頭超濃，加麵免費",
    4: "護城河旁的小咖啡店，手沖很穩，還有自家做的檸檬塔",
    9: "南寮漁港的魚市場，現切刺身一盤 200，海鮮丼也很大碗",
    11: "古早味雪花冰，芒果季限定",
}
