"""
檢查 data/processed/places/*.json 是否符合 contract/processed_post.schema.json。

    py ai/check_contract.py              # 檢查所有處理後的檔案
    py ai/check_contract.py 某個檔案.json  # 檢查指定檔案(例如組員給你的範例)
"""

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

BASE_DIR = Path(__file__).resolve().parent          # ai/
REPO_ROOT = BASE_DIR.parent                          # 專案最外層(contract/ 在這裡)
SCHEMA = json.loads((REPO_ROOT / "contract" / "processed_post.schema.json").read_text(encoding="utf-8"))
validator = Draft202012Validator(SCHEMA)

files = [Path(p) for p in sys.argv[1:]] or sorted((BASE_DIR / "data" / "processed" / "places").glob("*.json"))
if not files:
    print("沒有可檢查的檔案")
    sys.exit(0)

bad = 0
for f in files:
    try:
        data = json.loads(f.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        bad += 1
        print(f"✗ {f.name}\n    不是合法的 JSON:{e}")
        continue
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        bad += 1
        print(f"✗ {f.name}")
        for e in errors:
            where = "/".join(str(p) for p in e.path) or "(最外層)"
            print(f"    {where}: {e.message}")
    else:
        print(f"✓ {f.name}")

print(f"\n{len(files) - bad}/{len(files)} 個檔案符合格式")
sys.exit(1 if bad else 0)
