#!/usr/bin/env python3
"""ultimatespecs generation pages of the Korean makers — a power voice of the Korean catalog (B61-ASIA, 2026-12-08).

ultimatespecs.com robots.txt: «Crawl-delay: 30», nothing we read is disallowed. The B61 cache
(~/.cache/autogood/ultimatespecs, «Brand_M<id>_<Name>.html») already holds the European generation pages; this reads the
model family pages of Hyundai, Kia, Genesis, KGM, Chevrolet and Renault models sold in Korea and fetches the generation
pages still missing, one request every 30 s. A generation page lists its versions: name, year, hp / kW, cm³ — that is
all we take (tools/build-kr-catalog.py).

    python3 tools/collect-ultimatespecs-kr.py
"""
import os
import re
import subprocess
import time

CACHE = os.path.expanduser("~/.cache/autogood/ultimatespecs")
FAMILY_CACHE = os.path.expanduser("~/.cache/autogood/ultimatespecs-families")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128 Safari/537.36"
BASE = "https://www.ultimatespecs.com"
FAMILIES = [
    "Hyundai-models/Hyundai-Sonata", "Hyundai-models/Hyundai-Elantra", "Hyundai-models/Hyundai-Santa-Fe",
    "Hyundai-models/Hyundai-Tucson", "Hyundai-models/Hyundai-Kona", "Hyundai-models/Hyundai-Ioniq",
    "Hyundai-models/Hyundai-Accent", "Hyundai-models/Hyundai-i30", "Hyundai-models/Hyundai-i40",
    "Hyundai-models/Hyundai-Equus", "Hyundai-models/Hyundai-Ioniq-5", "Hyundai-models/Hyundai-Ioniq-6",
    "Genesis-models/Genesis-G70", "Genesis-models/Genesis-G80", "Genesis-models/Genesis-G90",
    "Genesis-models/Genesis-GV70", "Genesis-models/Genesis-GV80",
    "Kia-models/Kia-Optima---Magentis", "Kia-models/Kia-Carnival---Sedona", "Kia-models/Kia-Sorento",
    "Kia-models/Kia-Sportage", "Kia-models/Kia-Niro", "Kia-models/Kia-Soul", "Kia-models/Kia-Picanto",
    "Kia-models/Kia-Rio", "Kia-models/Kia-Carens", "Kia-models/Kia-Stonic", "KGM-models/KGM-Musso",
]
SINGLE = ["Hyundai/M11062/Palisade", "Hyundai/M3621/Veloster", "Hyundai/M4534/Veracruz", "Kia/M10639/Forte",
          "Kia/M11056/K5", "Kia/M9143/Stinger", "Kia/M10852/Seltos", "Kia/M10637/Telluride"]
_last = [0.0]


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return open(path, encoding="utf8", errors="replace").read()
    wait = 30 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    body = subprocess.run(["curl", "-s", "-L", "--max-time", "60", "-A", UA, url], capture_output=True).stdout
    _last[0] = time.time()
    text = body.decode("utf8", "replace")
    if len(text) > 5000:
        open(path, "w", encoding="utf8").write(text)
    print(f"  {url} -> {len(text)}", flush=True)
    return text


def main():
    os.makedirs(CACHE, exist_ok=True)
    os.makedirs(FAMILY_CACHE, exist_ok=True)
    pages = set(SINGLE)
    for fam in FAMILIES:
        text = get(f"{BASE}/car-specs/{fam}", os.path.join(FAMILY_CACHE, fam.split("/")[1] + ".html"))
        brand = fam.split("-models")[0]
        pages |= set(re.findall(rf'href="/car-specs/({brand}/M\d+/[^"#?]+)"', text))
    todo = []
    for page in sorted(pages):
        brand, mid, name = page.split("/")
        path = os.path.join(CACHE, f"{brand}_{mid}_{name.replace('(', '_').replace(')', '_')}.html")
        if not os.path.exists(path):
            todo.append((page, path))
    print(f"{len(pages)} generation pages, {len(todo)} to fetch (~{len(todo) // 2} min)", flush=True)
    for page, path in todo:
        get(f"{BASE}/car-specs/{page}", path)
    print("done")


if __name__ == "__main__":
    main()
