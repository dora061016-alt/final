"""可調整的設定值，集中放在這裡方便修改。"""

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
