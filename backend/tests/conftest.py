import os

# 測試一律用假資料，不需要開黃子瑄的後端
os.environ.setdefault("PLACES_SOURCE", "mock")

# 測試不連 Google：關掉語意搜尋（就算 backend/.env 有金鑰）
os.environ["GEMINI_API_KEY"] = ""
