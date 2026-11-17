"""距離計算"""

import math

EARTH_RADIUS_M = 6_371_000


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """兩個經緯度之間的直線距離（Haversine 公式），單位：公尺"""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lon2 - lon1)
    h = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(h)))


def format_distance(meters: float) -> str:
    """把公尺轉成好讀的文字"""
    # 先四捨五入再判斷，避免 999.6 公尺顯示成「1000 公尺」
    if round(meters) < 1000:
        return f"{round(meters)} 公尺"
    return f"{meters / 1000:.1f} 公里"
