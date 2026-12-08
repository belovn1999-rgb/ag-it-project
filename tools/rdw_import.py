#!/usr/bin/env python3
"""RDW (Netherlands) registered vehicles → data/rdw-first-years.json: in which year each engine size of a model first
appears in the Dutch register (B61, plan «основные марки ≥ 90–95 %», 2026-12-07).

opendata.rdw.nl, dataset «Open Data RDW: Gekentekende_voertuigen» (m9d7-ebf2; CC0): every car registered in the
Netherlands with its maker, trade name, engine capacity in cm³ and date of first admission (anywhere: an import keeps
its first date). The register goes back decades, so it sees engines started before 2010 that the EU register (EEA,
2011 on) does not. One aggregate query per maker (trade name × cm³ × year of first admission → count), 3 s apart;
nothing per car is kept. Power and fuel are not in this dataset: a voice by cm³ alone (tools/version_years.py).

    python3 tools/rdw_import.py
"""
import collections
import csv
import json
import os
import subprocess
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foreign_names import Matcher, make_key  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "rdw-first-years.json")
CACHE = os.path.expanduser("~/.cache/autogood/registries/rdw")
URL = "https://opendata.rdw.nl/resource/m9d7-ebf2.json"
UA = "Mozilla/5.0 (research script)"
# RDW maker names that are ours under another spelling.
ALIASES = {"VW": "VOLKSWAGEN", "BMW I": "BMW", "MERCEDES-AMG": "MERCEDES-BENZ", "JAGUAR CARS": "JAGUAR",
           "TESLA MOTORS": "TESLA"}


def query(make):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, make.replace(" ", "_").replace("/", "_") + ".json")
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf8"))
        except ValueError:
            os.remove(path)
    params = {"$select": "handelsbenaming,cilinderinhoud,date_extract_y(datum_eerste_toelating_dt) as y,count(*) as n",
              "$where": f"merk='{make}' AND voertuigsoort in('Personenauto','Bedrijfsauto')",
              "$group": "handelsbenaming,cilinderinhoud,y", "$limit": "50000"}
    url = URL + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        subprocess.run(["curl", "-s", "--max-time", "300", "-A", UA, "-o", path, url], check=False)
        time.sleep(3)
        try:
            data = json.load(open(path, encoding="utf8"))
            if isinstance(data, list):
                return data
        except ValueError:
            pass
        os.remove(path)
        time.sleep(30 * (attempt + 1))
    print(f"{make}: RDW не ответил", flush=True)
    return []


def main():
    ours = list(csv.DictReader(open(os.path.join(ROOT, "data", "model-engines.csv"), encoding="utf-8-sig"), delimiter=";"))
    matcher = Matcher(ours)
    our_make = {make_key(r["Марка"]): r["Марка"] for r in ours}
    makes = json.load(open(os.path.join(CACHE, "makes.json"), encoding="utf8")) if os.path.exists(
        os.path.join(CACHE, "makes.json")) else None
    if makes is None:
        params = {"$select": "merk,count(*) as n", "$where": "voertuigsoort in('Personenauto','Bedrijfsauto')",
                  "$group": "merk", "$having": "count(*) > 500", "$limit": "5000"}
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run(["curl", "-s", "--max-time", "300", "-A", UA, "-o", os.path.join(CACHE, "makes.json"),
                        URL + "?" + urllib.parse.urlencode(params)], check=False)
        makes = json.load(open(os.path.join(CACHE, "makes.json"), encoding="utf8"))
    counts = collections.Counter()
    seen = collections.Counter()
    for entry in makes:
        rdw_make = entry["merk"]
        key = make_key(ALIASES.get(rdw_make, rdw_make))
        if key not in our_make:
            continue
        for row in query(rdw_make):
            seen["all"] += 1
            cm3, year = int(row.get("cilinderinhoud") or 0), int(row.get("y") or 0)
            if not cm3 or not year:
                continue
            model = matcher.model(our_make[key], row.get("handelsbenaming", ""))
            if not model:
                seen["no model"] += 1
                continue
            counts[(our_make[key], model, cm3, year)] += int(row["n"])
            seen["kept"] += 1
    json.dump({"source": "RDW (Netherlands) open data «Gekentekende voertuigen» (opendata.rdw.nl, m9d7-ebf2), CC0: "
                         "cars by trade name, cm³ and year of first admission",
               "fields": ["make", "model", "cm3", "year", "cars"],
               "rows": [[*k, n] for k, n in sorted(counts.items())]},
              open(OUT, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{dict(seen)} -> {len(counts)} lines -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
