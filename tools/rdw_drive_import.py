#!/usr/bin/env python3
"""RDW (Netherlands): which axles drive the cars of a model → data/rdw-drive.json, a voice for the drive (B61, plan
«основные марки ≥ 90 %», 2026-12-26).

opendata.rdw.nl, CC0, three datasets joined by the plate: «Gekentekende_voertuigen» (m9d7-ebf2: maker, trade name,
cm³, date of first admission), «…_brandstof» (8ys7-d773: fuel, kW, hybrid class) and «…_assen» (3huj-srit: axle
number and «aangedreven_as» J / N — filled for about a third of the cars). Axle 1 is the front one: 1J 2N — front,
1N 2J — rear, 1J 2J — all-wheel.

Only for rows whose drive one source states (data/model-engines.csv, 33 main brands, EU, on sale since 2010; petrol,
diesel, hybrids — no electric cars: no cm³ to select them by). Per (model, cm³): the trade names the RDW cache of
tools/rdw_import.py maps to the model, then up to 300 cars of those names with the cm³ (± 3) first admitted in the
rows' years, their fuel lines and axles. Kept: counts per (model, year, kW, cm³, fuel, drive) — no plate leaves the
local cache (~/.cache/autogood/registries/rdw-drive). 2 s between requests.

    python3 tools/rdw_drive_import.py            # all groups (resumes from the cache)
    python3 tools/rdw_drive_import.py --limit 20 # a trial
"""
import collections
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foreign_names import Matcher, make_key  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "rdw-drive.json")
YEARS_CACHE = os.path.expanduser("~/.cache/autogood/registries/rdw")
CACHE = os.path.expanduser("~/.cache/autogood/registries/rdw-drive")
BASE = "https://opendata.rdw.nl/resource/"
UA = "Mozilla/5.0 (research script)"
ALIASES = {"VW": "VOLKSWAGEN", "BMW I": "BMW", "MERCEDES-AMG": "MERCEDES-BENZ", "JAGUAR CARS": "JAGUAR",
           "TESLA MOTORS": "TESLA"}
ELECTRIC = "Elektriciteit"
FUEL = {"Benzine": "p", "Diesel": "d", "LPG": "lpg", "CNG": "cng", "Alcohol": "e85"}


def get(dataset, params):
    url = BASE + dataset + ".json?" + urllib.parse.urlencode(params)
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest()[:20] + ".json")
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf8"))
        except ValueError:
            os.remove(path)
    for attempt in range(3):
        subprocess.run(["curl", "-s", "--max-time", "120", "-A", UA, "-o", path, url], check=False)
        time.sleep(2)
        try:
            data = json.load(open(path, encoding="utf8"))
            if isinstance(data, list):
                return data
        except ValueError:
            pass
        if os.path.exists(path):
            os.remove(path)
        time.sleep(30 * (attempt + 1))
    print(f"RDW не ответил: {dataset} {params.get('$where', '')[:80]}", flush=True)
    return None


def quote(values):
    return ",".join("'" + v.replace("'", "''") + "'" for v in values)


def main_brands():
    names = []
    for line in open(os.path.join(ROOT, "docs", "MODEL-STATUS.md"), encoding="utf-8"):
        if line.startswith("| ") and not line.startswith("|---"):
            name = line.split("|")[1].strip()
            if name not in {"Марка", "33 основные марки", "остальные 36 марок", "все марки"}:
                names.append(name)
    return set(names[:33])


def span(row):
    years = [int(y) for y in re.findall(r"(?:19|20)\d\d", row["Годы версии"] or row["Годы (проверено)"] or row["Годы (источник)"])]
    if not years:
        return 0, 0
    text = row["Годы версии"] or row["Годы (проверено)"] or row["Годы (источник)"]
    return min(years), 2026 if "н. в." in text or text.rstrip().endswith("–") else max(years)


def fuel_code(lines):
    """RDW fuel lines of one car → the EEA-like code of tools/register_check.py."""
    kinds = {line.get("brandstof_omschrijving") for line in lines}
    base = next((FUEL[k] for k in kinds if k in FUEL), "")
    if ELECTRIC in kinds and base in ("p", "d"):
        plug = any("OVC" == (line.get("klasse_hybride_elektrisch_voertuig") or "")[:3] for line in lines)
        return ("phev" if base == "p" else "dphev") if plug else base + "_h"
    return base


def main():
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "model-engines.csv"), encoding="utf-8-sig"), delimiter=";"))
    matcher = Matcher(rows)
    brands = main_brands()
    groups = collections.defaultdict(lambda: [9999, 0])
    for r in rows:
        if r["Марка"] not in brands or r["Рынок"] or r["Топливо"] == "электро" or not r["Объём, см³"]:
            continue
        if r["Подтверждение: привод"].startswith(("подтверждено", "ручная проверка")):
            continue
        start, end = span(r)
        if end < 2010 or not start:
            continue
        g = groups[(r["Марка"], r["Модель"], int(r["Объём, см³"]))]
        g[0], g[1] = min(g[0], start), max(g[1], end)
    # Trade names of each model, from the per-maker aggregates tools/rdw_import.py keeps.
    names = collections.defaultdict(collections.Counter)
    makers = {}
    for path in os.listdir(YEARS_CACHE):
        if not path.endswith(".json") or path == "makes.json":
            continue
        rdw_make = path[:-5].replace("_", " ")
        ours = next((b for b in brands if make_key(b) == make_key(ALIASES.get(rdw_make, rdw_make))), None)
        if not ours:
            continue
        for line in json.load(open(os.path.join(YEARS_CACHE, path), encoding="utf8")):
            model = matcher.model(ours, line.get("handelsbenaming", ""))
            cm3 = int(line.get("cilinderinhoud") or 0)
            if model and cm3:
                names[(ours, model, cm3)][line["handelsbenaming"]] += int(line["n"])
                makers[(ours, model, cm3)] = rdw_make
    counts = collections.Counter()
    seen = collections.Counter()
    todo = sorted(groups.items())[:limit] if limit else sorted(groups.items())
    for n, ((brand, model, cm3), (start, end)) in enumerate(todo, 1):
        trade = collections.Counter()
        for (b, m, c), found in names.items():
            if b == brand and m == model and abs(c - cm3) <= 3:
                trade.update(found)
                maker = makers[(b, m, c)]
        if not trade:
            seen["no RDW name"] += 1
            continue
        top = [name for name, _ in trade.most_common(15)]
        where = (f"merk='{maker}' AND handelsbenaming in({quote(top)}) AND cilinderinhoud between {cm3 - 3} and {cm3 + 3}"
                 f" AND datum_eerste_toelating_dt between '{start}-01-01T00:00:00' and '{min(end + 1, 2026)}-12-31T00:00:00'")
        cars = get("m9d7-ebf2", {"$select": "kenteken,cilinderinhoud,datum_eerste_toelating", "$where": where,
                                 "$order": "kenteken", "$limit": "300"})
        if not cars:
            seen["no cars"] += 1
            continue
        plates = [c["kenteken"] for c in cars]
        fuel, axles = collections.defaultdict(list), collections.defaultdict(dict)
        for i in range(0, len(plates), 150):
            chunk = quote(plates[i:i + 150])
            for line in get("8ys7-d773", {"$select": "kenteken,brandstof_omschrijving,nettomaximumvermogen,"
                                                    "klasse_hybride_elektrisch_voertuig",
                                          "$where": f"kenteken in({chunk})", "$limit": "1000"}) or []:
                fuel[line["kenteken"]].append(line)
            for line in get("3huj-srit", {"$select": "kenteken,as_nummer,aangedreven_as",
                                          "$where": f"kenteken in({chunk}) AND aangedreven_as is not null",
                                          "$limit": "1000"}) or []:
                axles[line["kenteken"]][line["as_nummer"]] = line["aangedreven_as"]
        for car in cars:
            plate = car["kenteken"]
            ax = axles.get(plate, {})
            drive = {("J", "N"): "f", ("N", "J"): "r", ("J", "J"): "4"}.get((ax.get("1"), ax.get("2")))
            lines = fuel.get(plate, [])
            kw = max((float(line.get("nettomaximumvermogen") or 0) for line in lines), default=0)
            if not drive or not kw or not lines:
                seen["car without drive or kW"] += 1
                continue
            counts[(brand, model, int(car["datum_eerste_toelating"][:4]), round(kw), int(car["cilinderinhoud"]),
                    fuel_code(lines), drive)] += 1
            seen["car kept"] += 1
        if n % 25 == 0:
            print(f"{n} / {len(todo)} групп, {dict(seen)}", flush=True)
    json.dump({"source": "RDW (Netherlands) open data, CC0: «Gekentekende_voertuigen» (m9d7-ebf2), «…_brandstof» "
                         "(8ys7-d773), «…_assen» (3huj-srit, driven axles); a sample of up to 300 cars per model and "
                         "cm³, counts only",
               "fields": ["make", "model", "year", "kw", "cm3", "fuel", "drive", "cars"],
               "rows": [[*k, v] for k, v in sorted(counts.items())]},
              open(OUT, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(todo)} групп, {dict(seen)} -> {len(counts)} строк -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
