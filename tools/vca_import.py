#!/usr/bin/env python3
"""VCA (United Kingdom) car fuel data → data/vca-vehicles.json: the gearbox of an engine (B61, plan «основные марки
≥ 90–95 %», 2026-12-07).

The Vehicle Certification Agency publishes every new car version sold in the UK, edition by edition since 2000
(carfueldata.vehicle-certification-agency.gov.uk → Download data; Crown copyright, re-use under the Open Government
Licence): maker, model, description, transmission («M5», «A6», «SAT5», «CVT»), engine capacity in cm³, fuel, and from
2019 the power in kW (older descriptions sometimes «1.6 (120 bhp)», «150PS»). An official register, independent of
ADAC, autocentrum, ultimatespecs and the French ADEME. Kept: our make and model (tools/foreign_names.py, as EEA, EPA
and ADEME), the year of the edition, kW (0 when the edition gives none), cm³, fuel, the gearboxes and whether the
description names all-wheel drive.

    python3 tools/vca_import.py ~/.cache/autogood/registries/vca
"""
import collections
import csv
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foreign_names import Matcher, make_key  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "vca-vehicles.json")
AWD = re.compile(r"\b(4X4|4MOTION|QUATTRO|XDRIVE|4MATIC|AWD|ALL4|4WD|ALLGRIP|Q4|E-FOUR|4XE|ALL-WHEEL)\b", re.I)
BHP = re.compile(r"(\d{2,3})\s*(?:bhp|hp|ps)\b", re.I)
EDITION = re.compile(r"z-(?:[a-z]+)?(\d{4})")


def fuel(text, powertrain=""):
    text, powertrain = (text or "").lower(), (powertrain or "").lower()
    if "plug-in" in powertrain or "phev" in powertrain or "/" in text and "electric" in text:
        return "phev"
    if text.strip() in ("electricity", "electric") or "bev" in powertrain:
        return "ev"
    hybrid = ("hybrid" in text or "electric" in text) and "mild" not in powertrain and "mhev" not in powertrain
    if "diesel" in text:
        return "d_h" if hybrid else "d"
    if "petrol" in text:
        return "p_h" if hybrid else "p"
    if "lpg" in text:
        return "lpg"
    if "cng" in text or "gas" in text:
        return "cng"
    return ""


def gearbox(code):
    code = (code or "").strip().upper()
    if code.startswith(("M", "MANUAL")):
        return "m"
    if code[:1] in ("A", "S", "C", "D", "Q") or code.startswith(("AUTO", "CVT")):
        return "a"
    return ""


def number(text):
    try:
        return float(re.sub(r"[^\d.]", "", str(text)) or 0)
    except ValueError:
        return 0.0


def editions(folder):
    for path in sorted(glob.glob(os.path.join(folder, "x", "*", "**", "*.csv"), recursive=True)):
        found = EDITION.search(path)
        if not found or "manual_text" in path or "Erratum" in path:
            continue
        year = int(found.group(1))
        lines = open(path, encoding="latin1", errors="replace").read().splitlines()
        # Some editions (May 2005) put title lines above the header.
        head = next((i for i, line in enumerate(lines) if line.lower().lstrip('"').startswith("manufacturer")), 0)
        rows = list(csv.DictReader(lines[head:]))

        def pick(row, *names):
            for name in names:
                for key, value in row.items():
                    if key and key.strip().lower() == name.lower():
                        return value or ""
            return ""

        out = []
        for row in rows:
            name = pick(row, "Description")
            kw = number(pick(row, "Engine Power (Kw)", "Engine Power (kW)"))
            if not kw and (bhp := BHP.search(name)):
                kw = round(int(bhp.group(1)) * 0.7355) if "ps" in bhp.group(0).lower() else round(int(bhp.group(1)) * 0.7457)
            out.append({"make": pick(row, "Manufacturer", "Manufacturers", "Manufacturer/Model"), "model": pick(row, "Model"), "name": name,
                        "fuel": fuel(pick(row, "Fuel Type"), pick(row, "Powertrain")), "kw": kw,
                        "box": pick(row, "Transmission", "Trans-mission"), "cm3": int(number(pick(row, "Engine Capacity", "Engine Capacity cc")))})
        yield year, out


def main(folder):
    ours = list(csv.DictReader(open(os.path.join(ROOT, "data", "model-engines.csv"), encoding="utf-8-sig"), delimiter=";"))
    matcher = Matcher(ours)
    our_make = {make_key(r["Марка"]): r["Марка"] for r in ours}
    lines = collections.defaultdict(lambda: [set(), set()])
    seen = collections.Counter()
    for year, rows in editions(folder):
        for row in rows:
            seen["all"] += 1
            key = make_key(row["make"])
            box = gearbox(row["box"])
            if key not in our_make or not row["fuel"] or not (row["cm3"] or row["fuel"] == "ev"):
                continue
            model = matcher.model(row["make"], row["model"]) or matcher.model(row["make"], row["name"])
            if not model:
                seen["no model"] += 1
                continue
            entry = lines[(our_make[key], model, year, round(row["kw"]), 0, row["cm3"], row["fuel"])]
            if box:
                entry[0].add(box)
            entry[1].add("4" if AWD.search(" ".join((row["name"], row["model"]))) else "2")
            seen["kept"] += 1
    json.dump({"source": "VCA (UK): «Car fuel and emissions information», editions 2000–2025 "
                         "(carfueldata.vehicle-certification-agency.gov.uk); Crown copyright, Open Government Licence",
               "fields": ["make", "model", "year", "kw", "litres", "cm3", "fuel", "gearboxes", "drives"],
               "rows": [[*k, "".join(sorted(b)), "".join(sorted(d))] for k, (b, d) in sorted(lines.items())]},
              open(OUT, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{dict(seen)} -> {len(lines)} lines of our models -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/.cache/autogood/registries/vca"))
