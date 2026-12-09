"""
三人資料格式自動檢查（改完程式、上傳之前跑一次）

    py tools/check_formats.py          （Mac：python3 tools/check_formats.py）

會用暫存資料夾開一個後端（port 8013），不會動到你的 places.db。
需要網路（後端要連 OpenStreetMap 查座標），大約 30 秒～1 分鐘。

檢查內容：
  1. 啟動合併後的後端（暫存複本，不動真的 places.db）
  2. 匯入貼文 → 跑 AI worker → 等後端查座標
  3. 呼叫每個 API，拿真實回傳資料
  4. 讀 Swift 的 Decodable / Encodable 結構，逐欄位比對
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PORT = 8013
B = f"http://127.0.0.1:{PORT}"
problems, passes = [], []


def ok(msg): passes.append(msg)
def bad(msg): problems.append(msg)


# ---------------------------------------------------------------- Swift 結構
def parse_swift(files):
    structs = {}
    for f in files:
        text = f.read_text(encoding="utf-8")
        for m in re.finditer(r"struct (\w+)\s*:\s*([^{]+)\{", text):
            name, protos = m.group(1), m.group(2)
            if "codable" not in protos.lower():
                continue
            i = j = m.end(); depth = 1
            while depth:
                depth += (text[j] == "{") - (text[j] == "}"); j += 1
            fields, d = [], 0
            for line in text[i:j - 1].splitlines():
                s = line.strip()
                if d == 0:
                    fm = re.match(r"(?:let|var)\s+(\w+)\s*:\s*([^=/{]+?)\s*(=[^{]*)?(//.*)?$", s)
                    if fm:
                        fields.append((fm.group(1), fm.group(2).strip()))
                d += line.count("{") - line.count("}")
            structs[name] = {"file": f.name, "protos": protos, "fields": fields}
    return structs


def snake(name):  # JSONDecoder .convertFromSnakeCase 的反向
    return re.sub(r"([A-Z])", lambda m: "_" + m.group(1).lower(), name)


def check(value, typ, structs, path, errs):
    optional = typ.endswith("?")
    base = typ.rstrip("?")
    if value is None:
        if not optional:
            errs.append(f"{path}：Swift 是 {typ}（不能是空的），後端給 null → App 會解碼失敗")
        return
    if base.startswith("["):
        if not isinstance(value, list):
            errs.append(f"{path}：Swift 要陣列，後端給 {type(value).__name__}")
            return
        for k, v in enumerate(value):
            check(v, base[1:-1], structs, f"{path}[{k}]", errs)
        return
    expect = {"Int": lambda v: isinstance(v, int) and not isinstance(v, bool),
              "Double": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
              "String": lambda v: isinstance(v, str),
              "Bool": lambda v: isinstance(v, bool)}
    if base in expect:
        if not expect[base](value):
            errs.append(f"{path}：Swift 是 {base}，後端給 {type(value).__name__}（{value!r}）")
        return
    if base in structs:
        if not isinstance(value, dict):
            errs.append(f"{path}：Swift 要物件 {base}，後端給 {type(value).__name__}")
            return
        for fname, ftype in structs[base]["fields"]:
            key = snake(fname)
            if key not in value:
                if not ftype.endswith("?"):
                    errs.append(f"{path}.{key}：Swift 的 {base}.{fname} 必填，後端沒有這個欄位")
                continue
            check(value[key], ftype, structs, f"{path}.{key}", errs)
        return
    errs.append(f"{path}：不認得的 Swift 型別 {typ}")


def decode(label, data, typ, structs):
    errs = []
    check(data, typ, structs, label, errs)
    if errs:
        bad(f"App 讀不懂 {label}：\n      " + "\n      ".join(errs[:6]))
    else:
        n = len(data) if isinstance(data, list) else 1
        ok(f"App 讀得懂 {label}（{typ}，{n} 筆）")


def encodable_keys_accepted(struct_name, structs, schema_name, openapi):
    props = openapi["components"]["schemas"][schema_name]["properties"]
    for fname, _ in structs[struct_name]["fields"]:
        if snake(fname) not in props:
            bad(f"App 送出的 {struct_name}.{fname} → `{snake(fname)}`，後端 {schema_name} 沒有這個欄位（會被默默忽略）")
            return
    ok(f"App 送出的 {struct_name} 欄位，後端 {schema_name} 都認得")


# ---------------------------------------------------------------- 啟動後端
tmp = Path(tempfile.mkdtemp())
shutil.copy(ROOT / "backend" / "finalproject1.py", tmp)
shutil.copytree(ROOT / "backend" / "app", tmp / "app", ignore=shutil.ignore_patterns("__pycache__"))
# USE_OSM=1：後端預設把找座標交給 App（Apple 地圖），這裡沒有 App，改用 OpenStreetMap 才測得到路線規劃
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "finalproject1:app", "--port", str(PORT)],
                          cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          env={**os.environ, "USE_OSM": "1", "PLACES_DB": str(tmp / "places.db")})
try:
    for _ in range(30):
        try:
            requests.get(f"{B}/openapi.json", timeout=1); break
        except requests.ConnectionError:
            time.sleep(0.5)
    openapi = requests.get(f"{B}/openapi.json").json()

    # ------------------------------------------------------------ 1. 分類一致
    sys.path[:0] = [str(ROOT / "ai"), str(tmp)]
    import catogorization
    from app import config
    swift_fallback = re.search(r'\["餐廳"[^\]]*\]', (ROOT / "ios/Correction/PlaceCorrectionView.swift").read_text(encoding="utf-8"))
    sets = {
        "AI（ai/catogorization.py）": set(catogorization.CATEGORIES),
        "後端（backend/app/config.py）": {c["name"] for c in config.CATEGORIES},
        "更正畫面備用清單（Swift）": set(json.loads(swift_fallback.group(0))) if swift_fallback else set(),
    }
    if len({frozenset(s) for s in sets.values()}) == 1:
        ok(f"6 個分類三邊一致：{'、'.join(c['name'] for c in config.CATEGORIES)}")
    else:
        bad("分類不一致：" + "；".join(f"{k}={sorted(v)}" for k, v in sets.items()))

    # ------------------------------------------------------------ 2. 匯入 + AI
    posts = [
        "🎉 #期間限定特典\n@wagyuclub_bydanny\nWAGYU CLUB 和牛俱樂部 忠孝店\n鍋物升級強勢回歸！\n📍 台北市大安區忠孝東路四段170巷6弄20號\n⏰ 11:30-14:30、17:30-22:00",
        "新竹散步🚶\n🔎新竹城隍廟\n📍新竹市北區中山路75號\n🔎東門城\n📍新竹市東區東門街\n🔎超級神秘不存在小店\n📍新竹市東區",
        "今天心情好好～ #日常",
    ]
    for t in posts:
        requests.post(f"{B}/import", json={"text": t, "source_app": "instagram"}).raise_for_status()
    w = subprocess.run([sys.executable, str(ROOT / "ai/worker.py"), "--base-url", B],
                       capture_output=True, text=True, encoding="utf-8")
    worker_out = w.stdout
    if "成功 2、看不出店名 1" in worker_out:
        ok("AI → 後端：worker 送的店家資料後端都收了（成功 2 篇、看不出店名 1 篇）")
    else:
        bad("AI → 後端 有問題：\n" + worker_out + w.stderr)
    for _ in range(60):  # 等後端查完座標
        if all(p["geo_status"] for p in requests.get(f"{B}/places").json()):
            break
        time.sleep(1)

    # AI 送出的欄位，後端 PlaceIn 都認得
    worker_keys = {"name", "category", "area", "address", "opening_hours"}
    wagyu = next((p for p in requests.get(f"{B}/places").json() if p["name"].startswith("WAGYU")), {})
    (ok if wagyu.get("opening_hours") == "11:30–14:30、17:30–22:00" else bad)(
        f"營業時間從貼文抓到並存進後端：{wagyu.get('opening_hours')}")
    place_in = set(openapi["components"]["schemas"]["PlaceIn"]["properties"])
    (ok if worker_keys <= place_in else bad)(f"AI 送出的欄位 {sorted(worker_keys)} 都在後端 PlaceIn 裡" if worker_keys <= place_in
                                            else f"AI 送出 {sorted(worker_keys - place_in)}，後端 PlaceIn 沒有")

    # ------------------------------------------------------------ 3. App 讀資料
    structs = parse_swift([ROOT / "ios/RoutePlanning/APIClient.swift",
                           ROOT / "ios/Correction/PlaceCorrectionView.swift",
                           ROOT / "ios/ShareExtension/ShareViewController.swift"])

    # Share Extension：照 Swift ImportBody 的編碼方式送一篇脆文，檢查回應，再刪掉（不影響後面的檢查）
    encodable_keys_accepted("ImportBody", structs, "SharedItem", openapi)
    r = requests.post(f"{B}/import", json={"url": "https://www.threads.com/@check/post/format-check",
                                           "text": None, "source_app": "threads"})
    if r.ok:
        decode("POST import（Share Extension）", r.json(), "ImportResult", structs)
        requests.delete(f"{B}/items/{r.json()['id']}")
    else:
        bad(f"POST import 失敗 {r.status_code}")
    decode("GET api/config", requests.get(f"{B}/api/config").json(), "AppConfig", structs)
    decode("GET api/categories", requests.get(f"{B}/api/categories").json(), "[Category]", structs)
    api_places = requests.get(f"{B}/api/places").json()
    decode("GET api/places", api_places, "[Place]", structs)
    search_hits = requests.get(f"{B}/api/places/search", params={"q": api_places[0]["name"]}).json()
    decode("GET api/places/search", search_hits, "[SearchResult]", structs)
    decode("GET items?needs_input=true", requests.get(f"{B}/items?needs_input=true").json(), "[SharedPost]", structs)
    decode("GET items", requests.get(f"{B}/items").json(), "[SharedPost]", structs)

    # 更正畫面：照 Swift PlaceInput / NewPlacesBody 的編碼方式送
    items = requests.get(f"{B}/items").json()
    nf = next((p for i in items for p in i["places"] if p["geo_status"] == "not_found"), None)
    if nf:
        r = requests.patch(f"{B}/places/{nf['id']}", json={"name": "好滴咖啡", "lat": 24.80, "lng": 120.97})
        decode("PATCH places/{id}（更正畫面修改）", r.json(), "SavedPlace", structs) if r.ok else bad(f"PATCH 失敗 {r.status_code}")
    else:
        bad("測試資料裡沒有『地圖查不到』的店家，PATCH 沒測到")
    failed = next(i for i in items if i["ai_status"] == "failed")
    r = requests.post(f"{B}/items/{failed['id']}/places",
                      json={"ai_status": "manual", "places": [{"name": "鬼金棒", "area": "台北市中山區", "category": "餐廳"}]})
    decode("POST items/{id}/places（更正畫面新增）", r.json(), "SharedPost", structs) if r.ok else bad(f"POST 失敗 {r.status_code}")
    encodable_keys_accepted("PlaceInput", structs, "PlaceUpdate", openapi)
    encodable_keys_accepted("PlaceInput", structs, "PlaceIn", openapi)
    encodable_keys_accepted("NewPlacesBody", structs, "PlacesCreate", openapi)

    # 路線規劃：照 Swift PlanRequest 的編碼方式送
    api_places = requests.get(f"{B}/api/places").json()  # 更正之後再拿一次
    selectable = [p["id"] for p in api_places if p["selectable"]]
    for label, start in [("從目前位置出發", {"type": "current_location", "latitude": 25.0418, "longitude": 121.5437}),
                         ("從某個店家出發", {"type": "place", "place_id": selectable[0]})]:
        r = requests.post(f"{B}/api/routes/plan", json={"start": start, "end": {"type": "auto"},
                                                         "place_ids": selectable, "optimize": True})
        if r.ok:
            decode(f"POST api/routes/plan（{label}）", r.json(), "PlannedRoute", structs)
        else:
            bad(f"POST api/routes/plan（{label}）失敗 {r.status_code}：{r.text[:120]}")
    encodable_keys_accepted("PlanRequest", structs, "PlanRequest", openapi)

    # ------------------------------------------------------------ 4. 兩種格式指向同一份資料
    raw = {p["id"]: p for p in requests.get(f"{B}/places").json()}
    api = {p["id"]: p for p in requests.get(f"{B}/api/places").json()}
    cat_id = {c["name"]: c["id"] for c in config.CATEGORIES}
    mism = [pid for pid in raw if pid not in api
            or raw[pid]["lat"] != api[pid]["latitude"] or raw[pid]["lng"] != api[pid]["longitude"]
            or cat_id.get(raw[pid]["category"], 6) != api[pid]["category_id"]
            or raw[pid]["post_url"] != api[pid]["source_url"]
            or raw[pid].get("opening_hours") != api[pid].get("opening_hours")]
    (ok if not mism else bad)(f"/places 和 /api/places 的 {len(raw)} 家店資料完全對得上（lat→latitude、分類→編號、post_url→source_url、營業時間）"
                              if not mism else f"/places 和 /api/places 對不上的店家：{mism}")

    # 座標合理性（東門城那種跑到別的城市）
    wrong_city = [p["name"] for p in raw.values() if p["lat"] and p["area"] and "新竹" in p["area"] and not 24.7 < p["lat"] < 24.9]
    (ok if not wrong_city else bad)("新竹的店座標都在新竹" if not wrong_city else f"座標跑到別的城市：{wrong_city}")

    print("\nAI worker 輸出：\n" + "\n".join("   " + l for l in worker_out.strip().splitlines()[2:-2]))
    print("\n店家最後狀態：")
    for p in raw.values():
        print(f"   {p['name']:<22} {p['category'] or '-':<5} geo={str(p['geo_status']):<9} lat={p['lat']}")
finally:
    server.terminate(); server.wait()
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n✅ 通過 {len(passes)} 項")
for m in passes: print("   ✓", m)
print(f"\n{'❌' if problems else '✅'} 問題 {len(problems)} 項")
for m in problems: print("   ✗", m)

sys.exit(1 if problems else 0)
