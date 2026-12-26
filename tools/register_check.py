"""Official registers as sources of the confirmation (stage 27, owner 2026-11-12).

EEA (data/eea-registrations.json, tools/eea_import.py): the engine — a car of our model with our fuel, cm³ within
30 and kW within 2 registered new in the EU in the version's years (to a year after). It also says the version
was sold in Europe.
ADEME (data/ademe-vehicles.json, tools/ademe_import.py, 2026-12-07): France's register — the gearbox and all-wheel drive.
EPA (data/epa-vehicles.json, tools/epa_import.py): the gearbox and the drive — the US versions of our model with
our litres and fuel in the version's years: which gearboxes (manual / automatic) and drives they have.
"""
import collections
import json
import os

import autocentrum

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EEA_FUEL = {"бензин": {"p", "p_h"}, "дизель": {"d", "d_h"}, "гибрид": {"p_h"}, "гибрид (дизель)": {"d_h"},
            "плагин-гибрид": {"phev", "dphev"}, "электро": {"ev"}, "газ (LPG)": {"lpg", "p"},
            "газ (CNG)": {"cng"}, "бензин/E85 (Flexible Fuel)": {"e85", "p"}}
EPA_FUEL = {"бензин": {"p"}, "дизель": {"d"}, "гибрид": {"hyb"}, "гибрид (дизель)": {"hyb"},
            "плагин-гибрид": {"phev"}, "электро": {"ev"}, "газ (CNG)": {"cng"}, "бензин/E85 (Flexible Fuel)": {"p"}}


def _load(name):
    path = os.path.join(ROOT, "data", name)
    return json.load(open(path, encoding="utf8")) if os.path.exists(path) else {}


def _int(value):
    try:
        return int(float(value or 0))
    except (TypeError, ValueError):
        return 0


def _span(row):
    start, end = autocentrum.our_years(str(row["Годы (проверено)"] or row["Годы (источник)"]))
    if _int(row.get("Год версии")):
        start = max(start or 0, _int(row["Год версии"])) or None
    return start, end or 2026


def eea_engines(rows):
    """{id(row): countries} — rows whose engine the EU register has in the version's years."""
    by_model = collections.defaultdict(list)
    for make, model, fuel, ec, kw, years, countries in _load("eea-registrations.json").get("rows", []):
        by_model[(make, model)].append((fuel, ec, kw, years, countries))
    found = {}
    for row in rows:
        lines = by_model.get((row["Марка"], row["Модель"]))
        fuels = EEA_FUEL.get(row["Топливо"])
        kw = _int(row["Мощность, кВт"])
        if not lines or not fuels or not kw:
            continue
        cm3 = _int(row["Объём, см³"])
        start, end = _span(row)
        if not start:
            continue
        best = 0
        for fuel, ec, their_kw, years, countries in lines:
            if fuel not in fuels or abs(their_kw - kw) > 2:
                continue
            if fuel != "ev" and cm3 and abs(ec - cm3) > 30:
                continue
            if any(start <= year <= end + 1 for year in years):
                best = max(best, countries)
        if best:
            found[id(row)] = best
    return found


def epa_options(rows):
    """{id(row): (gearbox codes, drive codes)} of the US versions like the row."""
    by_model = collections.defaultdict(list)
    for make, model, year, litres, fuel, boxes, drives in _load("epa-vehicles.json").get("eu", []):
        by_model[(make, model)].append((year, litres, fuel, boxes, drives))
    options = {}
    for row in rows:
        lines = by_model.get((row["Марка"], row["Модель"]))
        fuels = EPA_FUEL.get(row["Топливо"])
        if not lines or not fuels:
            continue
        cm3 = _int(row["Объём, см³"])
        litres = round(cm3 / 1000, 1) if cm3 else 0
        start, end = _span(row)
        if not start:
            continue
        boxes, drives = set(), set()
        for year, their_litres, fuel, their_boxes, their_drives in lines:
            if fuel not in fuels or not start <= year <= end + 1:
                continue
            if fuel != "ev" and (not litres or abs(their_litres - litres) > 0.05):
                continue
            boxes |= set(their_boxes)
            drives |= set(their_drives)
        if boxes or drives:
            options[id(row)] = (boxes, drives)
    return options


def ademe_options(rows):
    return _register_options("ademe-vehicles.json", rows)


def vca_options(rows):
    """The same from the UK's VCA (data/vca-vehicles.json, tools/vca_import.py; editions before 2019 give no kW — those
    lines match by cm³ alone)."""
    return _register_options("vca-vehicles.json", rows)


RDW_ENOUGH = 5


def rdw_drives(rows):
    """{id(row): drive code} — the Dutch register (data/rdw-drive.json, tools/rdw_drive_import.py, 2026-12-26): cars of
    our model with our fuel, kW (± 2) and cm³ (± 30) first admitted in the row's years (to a year after), whose driven
    axles are known. A voice only when at least RDW_ENOUGH such cars agree and the other drives are under 5 % of them
    (a slip of the register, not a version): 159 / Brera 3.2 JTS — Q4 and front-drive both — says nothing."""
    by_model = collections.defaultdict(list)
    for make, model, year, kw, cm3, fuel, drive, cars in _load("rdw-drive.json").get("rows", []):
        by_model[(make, model)].append((year, kw, cm3, fuel, drive, cars))
    out = {}
    for row in rows:
        lines = by_model.get((row["Марка"], row["Модель"]))
        fuels = EEA_FUEL.get(row["Топливо"])
        kw, cm3 = _int(row["Мощность, кВт"]), _int(row["Объём, см³"])
        start, end = _span(row)
        if not lines or not fuels or not kw or not cm3 or not start:
            continue
        seen = collections.Counter()
        for year, their_kw, their_cm3, fuel, drive, cars in lines:
            if fuel in fuels and start <= year <= end + 1 and abs(their_kw - kw) <= 2 and abs(their_cm3 - cm3) <= 30:
                seen[drive] += cars
        if not seen:
            continue
        drive, cars = seen.most_common(1)[0]
        if cars >= RDW_ENOUGH and sum(seen.values()) - cars < 0.05 * sum(seen.values()):
            out[id(row)] = drive
    return out


def _register_options(name, rows):
    """{id(row): (gearbox codes, drive codes)} of the French register (data/ademe-vehicles.json, tools/ademe_import.py):
    the versions of our model with our fuel and kW (± 2), litres of the description or cm³ like ours, on sale in the
    row's years (to a year after). Drives: «4» — the description names all-wheel drive, «2» — it does not; «2» only
    for models whose French descriptions name all-wheel drive somewhere (CX-7 2.2 MZR-CD: all-wheel only, never
    named — no «2» for it)."""
    by_model = collections.defaultdict(list)
    for make, model, year, kw, litres, cm3, fuel, boxes, drives in _load(name).get("rows", []):
        by_model[(make, model)].append((year, kw, litres, cm3, fuel, boxes, drives))
    options = {}
    for row in rows:
        lines = by_model.get((row["Марка"], row["Модель"]))
        fuels = EEA_FUEL.get(row["Топливо"])
        kw = _int(row["Мощность, кВт"])
        if not lines or not fuels or not kw:
            continue
        cm3 = _int(row["Объём, см³"])
        start, end = _span(row)
        if not start:
            continue
        boxes, drives = set(), set()
        for year, their_kw, litres, their_cm3, fuel, their_boxes, their_drives in lines:
            if fuel not in fuels or not start <= year <= end + 1:
                continue
            if their_kw and abs(their_kw - kw) > 2 or not their_kw and not (cm3 and their_cm3):
                continue
            if fuel != "ev" and cm3 and ((litres and abs(litres - round(cm3 / 1000, 1)) > 0.05) or
                                         (their_cm3 and abs(their_cm3 - cm3) > 30)):
                continue
            boxes |= set(their_boxes)
            drives |= set(their_drives)
        # «2» says front only where the register's descriptions name all-wheel drive somewhere in the model (CX-7
        # 2.2 MZR-CD: all-wheel only, never named) — or where no source knows all-wheel drive in the model at all
        # (tools/confirm.py: «2*»).
        if not any("4" in their_drives for *_, their_drives in lines) and "2" in drives:
            drives.discard("2")
            drives.add("2*")
        if boxes or drives:
            options[id(row)] = (boxes, drives)
    return options


def eea_mild(rows):
    """{id(row): (countries plain, countries hybrid)} — petrol / diesel rows from 2016: how the EU register files
    the same engine (fuel mode M — plain, H — hybrid, mild hybrids included)."""
    by_model = collections.defaultdict(list)
    for make, model, fuel, ec, kw, years, countries in _load("eea-registrations.json").get("rows", []):
        by_model[(make, model)].append((fuel, ec, kw, years, countries))
    out = {}
    for row in rows:
        base = {"бензин": "p", "дизель": "d"}.get(row["Топливо"])
        start, end = _span(row)
        if not base or not start or end < 2016:
            continue
        kw, cm3 = _int(row["Мощность, кВт"]), _int(row["Объём, см³"])
        plain = hybrid = 0
        for fuel, ec, their_kw, years, countries in by_model.get((row["Марка"], row["Модель"]), []):
            if abs(their_kw - kw) > 2 or abs(ec - cm3) > 30 or not any(max(start, 2016) <= y <= end + 1 for y in years):
                continue
            if fuel == base:
                plain = max(plain, countries)
            elif fuel == base + "_h":
                hybrid = max(hybrid, countries)
        if plain or hybrid:
            out[id(row)] = (plain, hybrid)
    return out

# The first edition each register has (tools/vca_import.py, tools/ademe_import.py): an engine first seen in a later
# edition started then (± a year: the UK lists in May–August); ADEME has no editions 2016–2025 — its first year says
# something only up to 2015.
REGISTER_FIRST_USEFUL = {"vca-vehicles.json": (2002, 2025), "ademe-vehicles.json": (2011, 2015)}


def register_first_years(name, rows):
    """{id(row): (first year, with kW)} — the first edition of the register where the row's engine appears (model,
    fuel family, kW ± 2 where the edition gives kW, else cm³ alone), within the row's generation. «with kW» False: the
    match was by cm³ alone (VCA before 2019) — another power of the same size may be the one listed."""
    by_model = collections.defaultdict(list)
    for make, model, year, kw, litres, cm3, fuel, boxes, drives in _load(name).get("rows", []):
        by_model[(make, model)].append((year, kw, litres, cm3, fuel))
    low, high = REGISTER_FIRST_USEFUL[name]
    out = {}
    for row in rows:
        lines = by_model.get((row["Марка"], row["Модель"]))
        fuels = EEA_FUEL.get(row["Топливо"])
        kw = _int(row["Мощность, кВт"])
        if not lines or not fuels or not kw:
            continue
        cm3 = _int(row["Объём, см³"])
        years = str(row["Годы (проверено)"] or row["Годы (источник)"])
        gen_from, gen_to = autocentrum.our_years(years)
        if not gen_from:
            continue
        found = []
        for year, their_kw, litres, their_cm3, fuel in lines:
            if fuel not in fuels or not gen_from - 1 <= year <= (gen_to or 2026) + 1:
                continue
            if their_kw and abs(their_kw - kw) > 2 or not their_kw and not (cm3 and their_cm3):
                continue
            if fuel != "ev" and cm3 and ((litres and abs(litres - round(cm3 / 1000, 1)) > 0.05) or
                                         (their_cm3 and abs(their_cm3 - cm3) > 30)):
                continue
            found.append((year, bool(their_kw)))
        if found:
            first = min(year for year, _ in found)
            if low <= first <= high:
                out[id(row)] = (first, any(with_kw for year, with_kw in found if year == first))
    return out


def rdw_first_years(rows, enough=3):
    """{id(row): year} — the first year the Dutch register (data/rdw-first-years.json, tools/rdw_import.py) has at
    least `enough` cars of the row's model with its cm³ (± 3), when that year falls inside the row's generation: the
    size is new to the model there (a size the model had before says nothing about this engine). By cm³ alone."""
    by_model = collections.defaultdict(lambda: collections.defaultdict(int))
    for make, model, cm3, year, cars in _load("rdw-first-years.json").get("rows", []):
        by_model[(make, model)][(cm3, year)] += cars
    out = {}
    for row in rows:
        lines = by_model.get((row["Марка"], row["Модель"]))
        cm3 = _int(row["Объём, см³"])
        if not lines or not cm3:
            continue
        per_year = collections.Counter()
        for (their_cm3, year), cars in lines.items():
            if abs(their_cm3 - cm3) <= 3:
                per_year[year] += cars
        years = sorted(y for y, cars in per_year.items() if cars >= enough)
        gen_from, _gen_to = autocentrum.our_years(str(row["Годы (проверено)"] or row["Годы (источник)"]))
        if years and gen_from and years[0] >= gen_from - 1:
            out[id(row)] = years[0]
    return out
