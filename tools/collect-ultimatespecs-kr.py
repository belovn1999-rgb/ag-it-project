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
import sys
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
# Chinese-market models (B61-ASIA China): family pages of the brands that ultimatespecs describes.
CN_FAMILIES = ["Volkswagen-models/Volkswagen-Tayron"]
CN_SINGLE_BRANDS = {"BYD": ["Han", "Dolphin", "Seal-U", "Atto-3", "Atto-2", "Dolphin-Surf-(EQE)", "Sealion-7", "BYD-Tang-(EU-Market)", "Seal"],
                    "Volkswagen": ["Magotan", "Lavida"], "Leapmotor": ["C10"], "Honda": ["Elysion"], "XPeng": ["XPeng-G9"]}
# Korea wave 2 (2026-12-09): older and export generations of the Korean catalog (Cerato = Forte, Magentis = Lotze,
# Getz = Click, Epica = Tosca, Captiva = Winstorm …) and the GM / Renault / SsangYong families.
KR2_FAMILIES = ["Chevrolet-models/Chevrolet-Aveo", "Chevrolet-models/Chevrolet-Matiz", "Chevrolet-models/Chevrolet-Malibu",
                "Chevrolet-models/Chevrolet-Trax", "Chevrolet-models/Chevrolet-Equinox", "Chevrolet-models/Chevrolet-Traverse",
                "Chevrolet-models/Chevrolet-Camaro", "Chevrolet-models/Chevrolet-Impala", "Chevrolet-models/Chevrolet-Tahoe",
                "Renault-models/Renault-Koleos", "Renault-models/Renault-Fluence", "Renault-models/Renault-Latitude",
                "Renault-models/Renault-Talisman", "Renault-models/Renault-Captur", "Renault-models/Renault-Arkana",
                "Renault-models/Renault-Zoe", "Renault-models/Renault-Clio", "Renault-models/Renault-Master",
                "Ssangyong-models/Ssangyong-Korando", "Ssangyong-models/Ssangyong-Tivoli", "Hyundai-models/Hyundai-Coupe"]
KR2_SINGLE = ["Kia/M651/Cerato-II", "Kia/M657/Opirus", "Kia/M659/Pride", "Hyundai/M677/Getz", "Hyundai/M678/Grandeur-IV",
              "Hyundai/M3544/Genesis-Coupe", "Hyundai/M13202/Staria", "Hyundai/M10005/Nexo", "Hyundai/M688/H-1",
              "Hyundai/M7518/Grand-Santa-Fe", "Hyundai/M1416/ix35", "Chevrolet/M1357/Cruze", "Chevrolet/M1405/Spark",
              "Chevrolet/M3495/Orlando", "Chevrolet/M739/Captiva", "Chevrolet/M743/Epica", "Chevrolet/M745/Kalos",
              "Chevrolet/M746/Lacetti", "Chevrolet/M756/Trailblazer", "Chevrolet/M4477/Volt",
              "Ssangyong/M13673/Torres", "Ssangyong/M1496/Actyon-Sports-Pick-Up", "Ssangyong/M6847/Rodius-II",
              "Ssangyong/M8465/Musso-Sports-Pick-Up", "Ssangyong/M8692/Tivoli-XLV", "Ssangyong/M8709/Rexton-W",
              "Ssangyong/M952/Actyon", "Ssangyong/M954/Kyron", "Ssangyong/M956/Rexton-I", "Ssangyong/M957/Rexton-II",
              "Ssangyong/M958/Rodius", "KGM/M15145/Rexton-(YK)", "KGM/M15151/Korando-(CW)", "KGM/M15160/Tivoli-(XK)",
              "KGM/M15165/Actyon", "KGM/M7004/Torres", "Renault/M9194/Twizy"]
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


def cn_pages():
    """The China models' generation links, from the brand pages of the B61 cache (ultimatespecs-brands)."""
    pages = set()
    brands = os.path.expanduser("~/.cache/autogood/ultimatespecs-brands")
    for brand, names in CN_SINGLE_BRANDS.items():
        text = open(os.path.join(brands, brand + ".html"), encoding="utf8", errors="replace").read()
        for link in re.findall(rf'href="/car-specs/({re.escape(brand)}[^"#?]*)"', text):
            if link.rsplit("/", 1)[-1] in names:
                if "-models/" in link:
                    fam = get(f"{BASE}/car-specs/{link}", os.path.join(FAMILY_CACHE, link.split("/")[1] + ".html"))
                    pages |= set(re.findall(rf'href="/car-specs/({brand}/M\d+/[^"#?]+)"', fam))
                else:
                    pages.add(link)
    return pages


def main():
    os.makedirs(CACHE, exist_ok=True)
    os.makedirs(FAMILY_CACHE, exist_ok=True)
    if "--cn" in sys.argv:
        pages = cn_pages()
        families = CN_FAMILIES
    elif "--kr2" in sys.argv:
        pages = set(KR2_SINGLE)
        families = KR2_FAMILIES
    else:
        pages = set(SINGLE)
        families = FAMILIES
    for fam in families:
        text = get(f"{BASE}/car-specs/{fam}", os.path.join(FAMILY_CACHE, fam.split("/")[1] + ".html"))
        brand = fam.split("-models")[0]
        pages |= set(re.findall(rf'href="/car-specs/({brand}/M\d+/[^"#?]+)"', text))
    todo = []
    # Classics (Camaro 1969, Impala 1976 …) are no part of the Korean or Chinese market of 2000+: a year 19xx in the page
    # name or an early generation of the US families is skipped.
    old = re.compile(r"19\d\d|Camaro-[1-4](st|nd|rd|th)-Gen|Impala-[1-8]-|Corvette-C[1-5]|Tahoe-(1st|2nd)", re.I)
    pages = {p for p in pages if not old.search(p)}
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
