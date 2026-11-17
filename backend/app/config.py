"""可調整的設定值，集中放在這裡方便修改。"""

import os

# 店家資料從哪裡來：
#   "backend"（預設）：讀黃子瑄後端的 GET /places
#   "mock"：用 mock_data.py 的假資料（跑測試、或黃子瑄的後端沒開時用）
PLACES_SOURCE = os.environ.get("PLACES_SOURCE", "backend")

# 黃子瑄後端（backend/finalproject1.py）的網址
PLACES_API_URL = os.environ.get("PLACES_API_URL", "http://127.0.0.1:8000")

# 固定的 6 個分類，與 ai/catogorization.py 的 CATEGORIES 相同。
# 後端存的是分類文字，這裡再對應到 App 用的編號和顏色。
CATEGORIES = [
    {"id": 1, "name": "餐廳", "color": "#E4572E"},
    {"id": 2, "name": "咖啡廳", "color": "#8B5E3C"},
    {"id": 3, "name": "拍照景點", "color": "#2E86AB"},
    {"id": 4, "name": "戶外自然", "color": "#3A9D5D"},
    {"id": 5, "name": "逛街購物", "color": "#6A4C93"},
    {"id": 6, "name": "其他", "color": "#8E8E93"},
]
# 分類是空的、或不在清單裡時，歸到「其他」
FALLBACK_CATEGORY_ID = 6

# 一次最多可選幾個地點（不含起點）
MAX_PLACES = 8

# 停留點數量 <= 這個值時，把所有順序都試一遍（保證最佳解）；超過則用近似演算法
EXACT_SEARCH_LIMIT = 9

# 一個 Google Maps 連結最多帶幾個途經點。
# 官方對手機的限制可能更少，請用實機測試後再調整；超過時會自動拆成好幾段連結。
MAX_WAYPOINTS_PER_LINK = 9

# 沒有分類顏色時使用的預設顏色
DEFAULT_COLOR = "#8E8E93"
START_COLOR = "#34C759"
END_COLOR = "#FF3B30"
