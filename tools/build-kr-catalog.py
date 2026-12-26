#!/usr/bin/env python3
"""The catalog of the South Korean domestic market (B61-ASIA, docs/MODEL-ASIA.md, owner 2026-12-08).

Sources, two independent voices per value (the B61 rule):
  - Wikipedia (ko, en) — data/model-kr-wiki.json: model -> generation -> engines as the articles state them for Korea
    («market»: KR) or without a market («global»); every row keeps its article URLs.
  - The makers' Korean price lists and catalogs, collected by the platform's VIN Check chat
    (`resources/data/vin-options/korea/<brand>/<model>.json` of the platform branch vin-option-lists; exported to
    ~/.cache/autogood/vin-korea/korea): engines with cc, fuel, gearbox, drives and the catalog's power.
  - Later: the Korea Energy Agency's fuel-economy register (data.go.kr 15139827 — cc, fuel, gearbox, year) once the
    owner has the key.

An engine of Wikipedia is confirmed by a price list of the same model and generation when the fuel family and the
displacement agree (cc ±30, or the litres of the engine name); then power (±3 %; a hybrid — the system's or the
combustion engine's), gearbox and drive are compared one by one.

    python3 tools/build-kr-catalog.py [--vin ~/.cache/autogood/vin-korea/korea] -> data/model-engines-kr.csv
"""
import argparse
import collections
import csv
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import asia_fixes  # noqa: E402
WIKI = os.path.join(ROOT, "data", "model-kr-wiki.json")
OUT = os.path.join(ROOT, "data", "model-engines-kr.csv")

FUEL = {"gasoline": "бензин", "diesel": "дизель", "lpg": "газ (LPG)", "hybrid": "гибрид", "plug-in hybrid": "plug-in гибрид",
        "electric": "электро", "hydrogen fuel cell": "водород", "lpg hybrid": "гибрид (LPG)"}
ELECTRIC = {"hybrid": "HEV", "plug-in hybrid": "PHEV", "electric": "EV", "hydrogen fuel cell": "FCEV"}
COLUMNS = ["Марка", "Модель", "Название (родное)", "Поколение", "Годы", "Рестайлинг, год", "Кузов", "Версия", "Топливо",
           "Электрификация", "Объём, см³", "Мощность, л.с.", "Мощность, кВт", "Коробка", "Привод", "Рынок",
           "Линии (комплектации)", "Место по продажам в Корее", "Продажи в Корее 2015–2025", "Подтверждение: мотор", "Подтверждение: мощность", "Подтверждение: коробка",
           "Подтверждение: привод", "Второй источник", "Примечание", "Источник",
           # The second pass (2026-12-09): the structure of the European catalog.
           "Продажи в Корее с", "Продажи в Корее по", "Фазы (рестайлинги)", "Фаза версии", "Годы мотора", "Кузов, двери, места",
           "Места версии", "Комплектации по фазам", "Особые версии", "Модельные годы",
           "Подтверждение: фазы", "Подтверждение: годы мотора", "Подтверждение: места", "Подтверждение: комплектации"]


def fuel_family(text):
    text = (text or "").lower()
    if "plug" in text or "phev" in text:
        return "phev"
    if "hybrid" in text or "하이브리드" in text:
        return "hev"
    if "electric" in text or "전기" in text or text == "ev":
        return "ev"
    if "hydrogen" in text or "수소" in text:
        return "fcev"
    if "lpg" in text or "lpi" in text:
        return "lpg"
    if "diesel" in text or "디젤" in text or "crdi" in text:
        return "diesel"
    return "petrol"


def litres(name):
    found = re.search(r"(?<![\d.])(\d)\.(\d)(?![\d])", name or "")
    return float(found.group(0)) if found else None


def gearboxes(text):
    """«6MT / 6AT», «8DCT (wet)», «자동 6단», «8단 DCT», «IVT», «1-speed reduction» -> {"6MT", "6AT"}…"""
    text = (text or "").upper().replace("단", "")
    out = set()
    for count, kind in re.findall(r"(\d{1,2})[- ]?(?:SPEED )?(MT|AT|DCT|DHT)", text):
        out.add(f"{count}{kind}")
    # «자동 6단», «10단 자동변속기», «수동 6단» (24.12: two-digit counts and the manual were lost — Tahoe, Porter).
    for count in re.findall(r"자동\s*(\d{1,2})", text) + re.findall(r"(\d{1,2})\s*자동", text):
        out.add(count + "AT")
    for count in re.findall(r"수동\s*(\d{1,2})", text) + re.findall(r"(\d{1,2})\s*수동", text):
        out.add(count + "MT")
    if "IVT" in text or "CVT" in text:
        out.add("CVT")
    if "REDUCTION" in text or "감속" in text:
        out.add("1-reduction")
    return out


def drives(text):
    text = (text or "").upper()
    out = set()
    if "FWD" in text:
        out.add("FWD")
    if "RWD" in text:
        out.add("RWD")
    if "AWD" in text or "4WD" in text:
        out.add("AWD")
    if "2WD" in text:
        out.add("2WD")
    return out


# The US register (EPA, data/model-engines-us.csv, B61 stage 27): a Korean model sold in the US under its name or
# another. It has no power; it confirms the engine (fuel and litres within the generation's years), the gearbox and
# the drive. A US version may have another gearbox than the Korean one — the EPA only confirms, never disputes.
US_NAMES = {("Hyundai", "Avante"): ["Elantra"], ("Hyundai", "Grandeur"): ["Azera"], ("Kia", "K5"): ["K5", "Optima"],
            ("Kia", "K3"): ["Forte"], ("Kia", "K7"): ["Cadenza"], ("Kia", "K9"): ["K900"], ("Kia", "Mohave"): ["Borrego"],
            ("Kia", "Carnival"): ["Carnival", "Sedona"], ("Chevrolet Korea", "Bolt EV"): ["Bolt EV", "BOLT"],
            ("Chevrolet Korea", "Trailblazer"): ["Trailblazer", "TrailBlazer"]}
US_BRAND = {"Chevrolet Korea": "Chevrolet"}
US_FUEL = {"бензин": "petrol", "дизель": "diesel", "гибрид": "hev", "плагин-гибрид": "phev", "электро": "ev"}


def us_gearbox(text):
    text = text or ""
    speeds = re.search(r"(\d+) ступ", text)
    if "вариатор" in text:
        return "CVT"
    if "одна ступень" in text:
        return "1-reduction"
    if speeds:
        kind = "MT" if "механика" in text else "DCT" if "робот" in text else "AT"
        return speeds.group(1) + kind
    return ""


def span(years):
    found = [int(y) for y in re.findall(r"(?:19|20)\d\d", years or "")]
    if not found:
        return None
    return found[0], (found[-1] if len(found) > 1 and not str(years).strip().endswith(("–", "-")) else 2026)


def load_epa():
    path = os.path.join(ROOT, "data", "model-engines-us.csv")
    out = collections.defaultdict(list)
    if os.path.exists(path):
        for row in csv.DictReader(open(path, encoding="utf-8-sig"), delimiter=";"):
            out[(row["Марка"], row["Модель"])].append(row)
    return out


def overlap_years(a, b):
    return min(a[1], b[1]) - max(a[0], b[0]) + 1


def epa_for(epa, brand, model, years, engine, siblings=()):
    """The EPA rows of the same model, overlapping years, fuel family and litres (± 0.1); not for EVs."""
    fam = fuel_family(engine.get("fuel"))
    gen = span(years)
    litre = (engine["cc"] / 1000) if engine.get("cc") else litres(engine.get("name"))
    if fam in ("ev", "fcev", "lpg") or not gen or not litre:
        return []
    name_up = (engine.get("name") or "").upper()
    turbo = re.search(r"T-?GDI|TURBO|T-MPI|TGDI|\bT\b|CRDI|VGT|E-VGT", name_up) or fam == "diesel"
    found = []
    for name in US_NAMES.get((brand, model), [model]):
        for row in epa.get((US_BRAND.get(brand, brand), name), []):
            their = span(row["Годы"])
            # One model year («2000») is that year only, not «from 2000 on» (Wildlander 2020 is not the RAV4 of 2000).
            if re.fullmatch(r"\s*(?:19|20)\d\d\s*", row["Годы"] or ""):
                their = (their[0], their[0])
            try:
                their_l = float(row["Объём, л"] or 0)
            except ValueError:
                continue
            # Turbo or not, as the engine name says («T-GDi», «turbo», «T-MPI») — a 1.6 MPI is not the US 1.6 T-GDi.
            if row["Наддув"] and bool(turbo) != ("турбо" in row["Наддув"]):
                continue
            # Two years in common, or the US row starts within the generation: the edge year of the previous
            # generation is not evidence (Elantra CN7 «2021–н. в.» vs Avante CN8 from 2026).
            if not their or min(their[1], gen[1]) - max(their[0], gen[0]) + 1 < 2 and not gen[0] - 1 <= their[0] <= gen[1]:
                continue
            # A US row that fits another Korean generation of the model as well or better belongs to neither
            # (Elantra «2026–н. в.» is the US 2026 model year of the CN7; in Korea 2026 is the CN8).
            mine = overlap_years(their, gen)
            if any(other != gen and overlap_years(their, other) >= mine for other in siblings):
                continue
            if US_FUEL.get(row["Топливо"]) == fam and abs(their_l - litre) <= 0.1:
                found.append(row)
    return found


def epa_ev_for(epa, brand, model, years, engine, siblings=()):
    """EPA rows of an electric car: the same model, overlapping years, electric, and the same kind of drive — all-wheel
    for a dual-motor or AWD version, two-wheel otherwise. The EPA gives no power, so it confirms the gearbox (one-speed
    reduction gear) and the drive only, not the engine (24.12)."""
    if fuel_family(engine.get("fuel")) != "ev" or not span(years):
        return []
    gen = span(years)
    name_up = (engine.get("name") or "").upper()
    ours = drives(engine.get("drive"))
    awd = "AWD" in ours or bool(re.search(r"DUAL MOTOR|AWD|4WD|\bGT\b|\bN\b|MAGMA|PERFORMANCE", name_up))
    found = []
    for name in US_NAMES.get((brand, model), [model]):
        for row in epa.get((US_BRAND.get(brand, brand), name), []):
            if row["Топливо"] != "электро":
                continue
            their = span(row["Годы"])
            if re.fullmatch(r"\s*(?:19|20)\d\d\s*", row["Годы"] or ""):
                their = (their[0], their[0])
            if not their or min(their[1], gen[1]) - max(their[0], gen[0]) + 1 < 1:
                continue
            mine = overlap_years(their, gen)
            if any(other != gen and overlap_years(their, other) > mine for other in siblings):
                continue
            if (row["Привод"] == "полный") == awd:
                found.append(row)
    return found


# The European registers (B61): EEA (EU new-car register: make, model, fuel, cm³, kW, years registered), ADEME
# (France) and VCA (UK): year, kW, litres / cm³, fuel, gearbox type (m / a), drive (4 / 2). A Korean model sold in
# Europe under its name or another. They confirm the engine by fuel, size and power (kW ± 2; a hybrid — by size, the
# register's kW is the combustion engine's), ADEME and VCA also the gearbox type and all-wheel drive. Only confirm.
EU_NAMES = {("Hyundai", "Avante"): ["Elantra"], ("Hyundai", "Grand Starex"): ["H-1"], ("Hyundai", "Casper Electric"): ["Inster"],
            ("Kia", "K5"): ["Optima"], ("Kia", "Morning"): ["Picanto"], ("Kia", "Niro EV"): ["Niro"], ("Kia", "Niro Plus"): ["Niro"],
            ("KG Mobility", "Korando C"): ["Korando"], ("KG Mobility", "Korando Turismo"): ["Rodius"],
            ("KG Mobility", "Rexton W"): ["Rexton"], ("KG Mobility", "Tivoli Air"): ["XLV"],
            ("Renault Korea", "XM3 / Arkana"): ["Arkana"], ("Renault Korea", "QM6"): ["Koleos"], ("Renault Korea", "QM5"): ["Koleos"],
            ("Renault Korea", "SM6"): ["Talisman"], ("Renault Korea", "QM3"): ["Captur"], ("Renault Korea", "Scenic E-Tech"): ["Scenic"],
            ("Chevrolet Korea", "Trax Crossover"): ["Trax"],
            # Renault Korea sold in Europe under Renault names: SM3 L38 = Fluence (with Fluence Z.E.), SM5 L43 = Latitude.
            # Older generations added 09.12 under their export names: Forte = Cerato, Lotze = Magentis, Pride = Rio,
            # Verna = Accent, Click = Getz, Gentra = Aveo, Tosca = Epica, Winstorm = Captiva, Super Rexton = Rexton.
            ("Kia", "Forte"): ["Forte", "Cerato"], ("Kia", "Lotze"): ["Magentis"], ("Kia", "Pride"): ["Rio", "Pride"],
            ("Hyundai", "Verna"): ["Accent"], ("Hyundai", "Click"): ["Getz"], ("Chevrolet Korea", "Gentra"): ["Aveo"],
            ("Chevrolet Korea", "Tosca"): ["Epica"], ("Chevrolet Korea", "Winstorm"): ["Captiva"],
            ("Chevrolet Korea", "Winstorm MAXX"): ["Captiva"], ("Chevrolet Korea", "Matiz"): ["Matiz", "Spark"],
            ("KG Mobility", "Super Rexton"): ["Rexton"],
            # 09.12, ultimatespecs wave 2: Maxcruz = Grand Santa Fe, Grandeur = XG / Grandeur IV (Azera), Gentra = Kalos,
            # Korando Sports = Actyon Sports II, Rexton Sports = Musso (export), Tivoli Air = Tivoli XLV.
            ("Hyundai", "Maxcruz"): ["Grand Santa Fe"], ("Hyundai", "Grandeur"): ["Grandeur", "XG"],
            ("Hyundai", "Veracruz"): ["Veracruz", "ix55"], ("Chevrolet Korea", "Gentra"): ["Aveo", "Kalos"],
            ("KG Mobility", "Korando Sports"): ["Actyon Sports"], ("KG Mobility", "Rexton Sports / Rexton Sports Khan"): ["Musso Sports", "Musso"],
            ("KG Mobility", "Tivoli Air"): ["XLV", "Tivoli XLV"], ("KG Mobility", "Actyon Sports"): ["Actyon Sports", "Actyon"],
            ("Renault Korea", "SM3"): ["Fluence"], ("Renault Korea", "SM5"): ["Latitude"], ("Renault Korea", "Zoe"): ["ZOE"]}
EU_BRAND = {"KG Mobility": ["KGM", "Ssangyong"], "Renault Korea": ["Renault"], "Chevrolet Korea": ["Chevrolet"]}
EU_FUEL = {"petrol": {"p", "e85"}, "diesel": {"d"}, "hev": {"p_h", "d_h"}, "phev": {"phev", "dphev"}, "ev": {"ev"}, "lpg": {"lpg"}}


def load_eu():
    out = collections.defaultdict(list)
    path = os.path.join(ROOT, "data", "eea-registrations.json")
    if os.path.exists(path):
        for make, model, fuel, cm3, kw, years, _c in json.load(open(path, encoding="utf8"))["rows"]:
            if years:
                out[(make, model)].append({"src": "EEA", "fuel": fuel, "cc": cm3, "kw": kw, "years": (min(years), max(years)),
                                           "box": "", "drive": ""})
    for name, src in (("ademe-vehicles.json", "ADEME"), ("vca-vehicles.json", "VCA")):
        path = os.path.join(ROOT, "data", name)
        if os.path.exists(path):
            for make, model, year, kw, lit, cm3, fuel, box, drive in json.load(open(path, encoding="utf8"))["rows"]:
                out[(make, model)].append({"src": src, "fuel": fuel, "cc": cm3 or round((lit or 0) * 1000), "litres_only": not cm3,
                                           "kw": kw, "years": (year, year), "box": box, "drive": drive})
    return out


def eu_for(eu, brand, model, years, engine, siblings=()):
    fam = fuel_family(engine.get("fuel"))
    gen = span(years)
    if not gen or fam == "fcev":
        return []
    cc = engine.get("cc") or (round(litres(engine.get("name")) * 1000) if litres(engine.get("name")) else None)
    ps = engine.get("ps") or (round(engine["kw"] / 0.7355) if engine.get("kw") else None)
    kw = engine.get("kw") or (ps * 0.7355 if ps else None)
    found = []
    for make in EU_BRAND.get(brand, [brand]):
        for name in EU_NAMES.get((brand, model), [model]):
            for row in eu.get((make, name), []):
                their = row["years"]
                if min(their[1], gen[1]) < max(their[0], gen[0]):
                    continue
                mine = overlap_years(their, gen)
                if any(other != gen and overlap_years(their, other) > mine for other in siblings):
                    continue
                if row["fuel"] not in EU_FUEL.get(fam, set()):
                    continue
                if fam == "ev":
                    if kw and row["kw"] and abs(row["kw"] - kw) <= 2:
                        found.append(row)
                    continue
                size = row["cc"] or 0
                # cm³ ± 30; a register that gives only litres (ADEME 2011–2015: «1.6») — ± 60.
                # Ours only by litres in the name («1.3 TCe» — 1 332 cm³, «1.5 dCi» — 1 461) — ± 60 as well.
                tolerance = 60 if row.get("litres_only") or not engine.get("cc") else 30
                if not cc or not size or abs(size - cc) > tolerance:
                    continue
                if fam in ("hev", "phev") or not kw or not row["kw"] or abs(row["kw"] - kw) <= 2:
                    found.append(row)
    return found


# The European catalog (B61, data/model-engines.csv) — the same model sold in Europe, read from ADAC, autocentrum and
# ultimatespecs (independent of Wikipedia). Each version is a voice named by its source; same matching as the
# registers; gearbox type and drive from the row.
B61_FUEL = {"бензин": "petrol", "дизель": "diesel", "гибрид": "hev", "плагин-гибрид": "phev", "электро": "ev", "газ (LPG)": "lpg"}


def load_b61():
    out = collections.defaultdict(list)
    for row in csv.DictReader(open(os.path.join(ROOT, "data", "model-engines.csv"), encoding="utf-8-sig"), delimiter=";"):
        if row.get("Рынок"):
            continue
        years = span(row.get("Годы версии") or row.get("Годы (проверено)") or row.get("Годы (источник)"))
        if not years:
            continue
        kw = row.get("Мощность, кВт") or ""
        out[(row["Марка"], row["Модель"])].append({
            "src": (row.get("Источник") or "справочник ЕС").split()[0], "fuel": B61_FUEL.get(row["Топливо"], ""),
            "cc": int(row["Объём, см³"]) if (row.get("Объём, см³") or "").isdigit() else 0,
            "kw": float(kw.replace(",", ".")) if re.fullmatch(r"[\d.,]+", kw) else 0, "years": years,
            "box": {"автомат": "a", "механика": "m"}.get(row.get("Коробка"), ""),
            "drive": {"полный": "4", "передний": "2", "задний": "2"}.get(row.get("Привод"), "")})
    return out


def b61_for(b61, brand, model, years, engine, siblings=()):
    fam = fuel_family(engine.get("fuel"))
    gen = span(years)
    if not gen:
        return []
    cc = engine.get("cc") or (round(litres(engine.get("name")) * 1000) if litres(engine.get("name")) else None)
    ps = engine.get("ps") or (round(engine["kw"] / 0.7355) if engine.get("kw") else None)
    kw = engine.get("kw") or (ps * 0.7355 if ps else None)
    found = []
    for make in EU_BRAND.get(brand, [brand]):
        for name in EU_NAMES.get((brand, model), [model]):
            for row in b61.get((make, name), []):
                their = row["years"]
                if min(their[1], gen[1]) < max(their[0], gen[0]):
                    continue
                if any(other != gen and overlap_years(their, other) > overlap_years(their, gen) for other in siblings):
                    continue
                if row["fuel"] != fam:
                    continue
                if fam == "ev":
                    if kw and row["kw"] and abs(row["kw"] - kw) <= 2:
                        found.append(row)
                    continue
                if not cc or not row["cc"] or abs(row["cc"] - cc) > (30 if engine.get("cc") else 60):
                    continue
                if fam in ("hev", "phev") or not kw or not row["kw"] or abs(row["kw"] - kw) <= 2:
                    found.append(row)
    return found


# Popularity (2026-12-08): the makers' official domestic sales by model (tools/kr_sales_import.py -> data/kr-sales.json;
# Hyundai with Genesis 2016–2025, Kia and KG Mobility 2015–2025). The file names -> our models.
SALES_ALIAS = {("Hyundai", "Santa-Fe"): "Santa Fe", ("Hyundai", "IONIQ"): "Ioniq", ("Hyundai", "IONIQ 5"): "Ioniq 5",
               ("Hyundai", "IONIQ 6"): "Ioniq 6", ("Hyundai", "IONIQ 9"): "Ioniq 9", ("Hyundai", "NEXO"): "Nexo",
               ("Hyundai", "EQ900"): "G90", ("Kia", "K7 / K8"): "K8", ("Kia", "BongoⅢ"): "Bongo III", ("Kia", "Bongo"): "Bongo III",
               ("Kia", "DE"): "Niro", ("Kia", "New Soul"): "Soul", ("Kia", "New Carens"): "Carens",
               ("KG Mobility", "Musso sports"): "Rexton Sports / Rexton Sports Khan",
               ("KG Mobility", "Musso Khan"): "Rexton Sports / Rexton Sports Khan",
               ("KG Mobility", "R/Sports"): "Rexton Sports / Rexton Sports Khan",
               ("KG Mobility", "R/Sports KHAN"): "Rexton Sports / Rexton Sports Khan",
               ("KG Mobility", "Torres HEV"): "Torres", ("KG Mobility", "Actyon HEV"): "Actyon", ("KG Mobility", "Torres EVX"): "Torres",
               ("KG Mobility", "토레스 EVX"): "Torres", ("KG Mobility", "Korando EV"): "Korando",
               ("KG Mobility", "K/Sports"): "Korando Sports", ("KG Mobility", "K/Turismo"): "Korando Turismo",
               ("KG Mobility", "Chairman"): "Chairman W"}



# ultimatespecs generation pages of the Korean makers (B61 cache + tools/collect-ultimatespecs-kr.py; Crawl-delay 30):
# each version — name, year, hp / kW, cm³. A voice of the engine (fuel, cm³ ± 30, turbo by name) and of the power
# (± 3 %). A page belongs to a generation by the Korean, US or European model name, by years (two years in common or
# the page starts within the generation) and not when it fits another generation of the model as well or better.
US_BRANDS = {"Hyundai": ["Hyundai", "Genesis"], "Genesis": ["Genesis", "Hyundai"], "Kia": ["Kia"], "KG Mobility": ["KGM", "Ssangyong", "SsangYong"],
             "Chevrolet Korea": ["Chevrolet"], "Renault Korea": ["Renault"]}
US_SECTION = {"petrol": "petrol", "diesel": "diesel", "hybrid": "hev", "plugin hybrid": "phev", "electric": "ev", "lpg": "lpg"}


def load_specs_pages():
    folder = os.path.expanduser("~/.cache/autogood/ultimatespecs")
    pages = collections.defaultdict(list)
    if not os.path.isdir(folder):
        return pages
    for path in glob.glob(os.path.join(folder, "*.html")):
        parts = os.path.basename(path)[:-5].split("_", 2)
        if len(parts) < 3:
            continue
        brand, _mid, rest = parts
        if brand not in {b for v in US_BRANDS.values() for b in v}:
            continue
        text = open(path, encoding="utf8", errors="replace").read()
        # «from 2019 to 2023», «from 2023» (still built), or one year «2022» (171 pages): then the page ends with its
        # newest version year.
        years = re.search(r"Production years:</b>\s*(from )?(\d{4})(?: to (\d{4}))?", text)
        if not years:
            continue
        name = re.sub(r"[-_]+", " ", rest).strip().lower()
        versions = []
        for table in re.findall(r"<table[^>]*class=\"table_versions\".*?</table>", text, re.S):
            head = re.search(r"<h2>([^<]+)</h2>", table)
            section = re.sub(r"\s*engines?$", "", (head.group(1) if head else "").strip().lower())
            for vname, year, hp, kw, cc in re.findall(
                    r'<a href="/car-specs/[^"]+">\s*([^<]+)</a> Specs</td><td>(\d{4})</td><td>(\d+) hp / (\d+) kW</td><td>(\d+) cm', table):
                fam = US_SECTION.get(section, "")
                low = vname.lower()
                if "plug" in low:
                    fam = "phev"
                elif "hybrid" in low or "hev" in low.split():
                    fam = "hev"
                elif "lpg" in low or "lpi" in low:
                    fam = "lpg"
                versions.append({"name": vname.strip(), "year": int(year), "kw": int(kw), "ps": round(int(kw) / 0.7355),
                                 "cc": int(cc), "fuel": fam, "turbo": bool(TURBO.search(vname))})
            if section == "electric":
                # Electric rows carry the battery instead of cm³: «Seal 83kWh 313HP | 2023 | 313 hp / 230 kW | 83 kWh».
                for vname, year, hp, kw in re.findall(
                        r'<a href="/car-specs/[^"]+">\s*([^<]+)</a> Specs</td><td>(\d{4})</td><td>(\d+) hp / (\d+) kW</td>', table):
                    versions.append({"name": vname.strip(), "year": int(year), "kw": int(kw), "ps": round(int(kw) / 0.7355),
                                     "cc": 0, "fuel": "ev", "turbo": False})
        start = int(years.group(2))
        if years.group(3):
            end = int(years.group(3))
        elif years.group(1):
            end = 2026
        else:
            end = max([start] + [v["year"] for v in versions])
        pages[brand].append({"name": name, "years": (start, end),
                             "versions": versions, "file": os.path.basename(path)})
    return pages


def specs_for(pages, brand, model, years, engine, siblings=()):
    gen = span(years)
    fam, litre, turbo = engine_key(engine)
    if not gen or fam in ("ev", "fcev") or not litre:
        return []
    names = {n.lower() for n in [model] + US_NAMES.get((brand, model), []) + EU_NAMES.get((brand, model), [])}
    names |= {p.strip().lower() for n in list(names) for p in n.split("/")}
    names = {re.sub(r"[-_]+", " ", n) for n in names}  # page names are written with spaces: «H-1» -> «h 1»
    found = []
    for make in US_BRANDS.get(brand, [brand]):
        for page in pages.get(make, []):
            if not any(page["name"] == n or page["name"].startswith(n + " ") for n in names):
                continue
            their = page["years"]
            if min(their[1], gen[1]) - max(their[0], gen[0]) + 1 < 2 and not gen[0] <= their[0] <= gen[1]:
                continue
            mine = overlap_years(their, gen)
            if any(other != gen and overlap_years(their, other) >= mine for other in siblings):
                continue
            for v in page["versions"]:
                if v["fuel"] != fam or abs(v["cc"] / 1000 - litre) > 0.03:
                    continue
                if fam != "diesel" and v["turbo"] != turbo:
                    continue
                found.append(v)
    return found


# The Korean fuel-label register (Korea Energy Agency, data.go.kr/data/15083023 — a file, no key; tools/kr_label_import.py
# -> data/kr-label.json): the certification name of every version sold in Korea since about 2015 — generation code,
# size and fuel, often gearbox and drive. The same market as Wikipedia's Korean tables: it confirms the engine (fuel,
# litres ± 0.06, turbo or not), the gearbox (speeds, or type only) and the drive. A row is given to one generation: by
# its code («쏘나타(DN8)»), else by its model year, else when the engine exists in one generation of the model only.
LABEL_PREFIX = re.compile(r"^(쉐보레|제네시스|현대|한국GM|르노삼성|르노)\s+")
LABEL_GENERIC = {"PE", "FL", "EV", "LWB", "PBV", "II", "III", "DM"}
# Names the register uses and our sources do not: «봉고 1톤» (Bongo III), «G4 렉스턴» (Rexton Y400 at launch),
# «콜레오스» (Grand Koleos 2024).
LABEL_ALIAS = {("Kia", "Bongo III"): {"봉고"}, ("KG Mobility", "Rexton"): {"G4렉스턴"}, ("Renault Korea", "Grand Koleos"): {"콜레오스"}}
TURBO = re.compile(r"T-?GDI|TURBO|T-MPI|TGDI|\bT\b|\dT\b|터보", re.I)


def label_keys(native):
    """«쉐보레 말리부» -> {"말리부"}; «XM3 → 아르카나» -> {"XM3", "아르카나"}; «봉고 Ⅲ» -> {"봉고3"}."""
    keys = set()
    for part in re.split(r"/|→", re.sub(r"\(.*?\)", "", native or "")):
        part = LABEL_PREFIX.sub("", part.strip()).replace("Ⅲ", "3").replace(" ", "")
        if part:
            keys.add(part.upper())
    return keys


def _kind(char):
    return "d" if char.isdigit() else "l" if "A" <= char <= "Z" else "h" if "가" <= char <= "힣" else ""


def label_prefix(name, key):
    """The name starts with the key, spaces ignored, and the key ends there: «SM6 2.0» / «아반떼1.6» / «K5(JF)» are
    SM6, 아반떼, K5; «K52», «레이» of «레이싱» are not."""
    taken, i = "", 0
    while i < len(name) and len(taken) < len(key):
        if name[i] != " ":
            taken += name[i]
        i += 1
    if taken != key:
        return False
    nxt = name[i:i + 1]
    return not nxt or nxt == " " or not _kind(nxt) or _kind(nxt) != _kind(key[-1])


def gen_codes(generation):
    return {c for c in re.findall(r"[A-Z]{1,3}\d{0,3}[A-Z]?\d?", (generation or "").upper()) if len(c) >= 2} - LABEL_GENERIC


def engine_key(engine):
    fam = fuel_family(engine.get("fuel"))
    litre = (engine["cc"] / 1000) if engine.get("cc") else litres(engine.get("name"))
    turbo = fam == "diesel" or bool(TURBO.search(engine.get("name") or ""))
    return fam, litre, turbo


def label_same(row, engine):
    fam, litre, turbo = engine_key(engine)
    if fam in ("ev", "fcev") or not litre or not row["litres"] or row["fuel"] != fam:
        return False
    if abs(row["litres"] - litre) > 0.06:
        return False
    # Hyundai, Kia and Genesis write «T-GDI» in the certification name; KGM («무쏘 가솔린 2.0» — the 2.0 turbo), Renault
    # Korea («SM6 1.3» — a TCe) and GM Korea («트랙스 1.4» — a turbo) do not, so there the size and fuel decide.
    return fam == "diesel" or row["brand"] not in ("Hyundai", "Kia") or row["turbo"] == turbo


def load_label(wiki):
    """{(brand, model, generation): [label rows]} — each row to one generation or to none."""
    path = os.path.join(ROOT, "data", "kr-label.json")
    out = collections.defaultdict(list)
    if not os.path.exists(path):
        return out
    rows = json.load(open(path, encoding="utf8"))["rows"]
    models = collections.defaultdict(list)
    for gen in wiki:
        models[(gen["brand"], gen["model"])].append(gen)
    keys = []
    for (brand, model), gens in models.items():
        for key in label_keys(gens[0].get("native_name")) | label_keys(model) | LABEL_ALIAS.get((brand, model), set()):
            keys.append((key, brand, model))
    keys.sort(key=lambda k: -len(k[0]))
    family = {"Hyundai": {"Hyundai", "Genesis"}}
    for row in rows:
        if not row["brand"]:
            continue
        name = re.sub(r"^(CHEVROLET|쉐보레)\s+", "", row["name"].upper().replace("Ⅲ", "3"))
        hit = next(((b, m) for k, b, m in keys if b in family.get(row["brand"], {row["brand"]}) and label_prefix(name, k)), None)
        if not hit:
            continue
        gens = [g for g in models[hit] if span(g.get("years"))]
        code = (row.get("code") or "").upper().split(" ")[0]
        chosen = [g for g in gens if code and any(code.startswith(c) for c in gen_codes(g.get("generation")))]
        if not chosen and row.get("year"):
            chosen = [g for g in gens if span(g["years"])[0] <= row["year"] <= span(g["years"])[1]]
            if len(chosen) > 1:
                chosen = [g for g in chosen if span(g["years"])[0] <= row["year"] - 1]
        if not chosen:
            chosen = [g for g in gens if span(g["years"])[1] >= 2012 and any(label_same(row, e) for e in g["engines"])]
        if len(chosen) == 1:
            out[(hit[0], hit[1], chosen[0].get("generation", ""))].append(row)
    return out


def sales_rank(wiki):
    path = os.path.join(ROOT, "data", "kr-sales.json")
    if not os.path.exists(path):
        return {}
    models = collections.defaultdict(set)
    for gen in wiki:
        models[gen["brand"]].add(gen["model"])
    total = collections.Counter()
    for row in json.load(open(path, encoding="utf8"))["rows"]:
        for name, units in row["domestic"].items():
            base = re.sub(r"\s+(S/B|Coupe|N)$", "", re.sub(r"\s*\(.*?\)", "", name).strip())
            brand = "Genesis" if row["brand"] == "Hyundai" and re.match(r"(G70|G80|G90|GV\d0|EQ900)", base) else row["brand"]
            model = SALES_ALIAS.get((row["brand"], base)) or SALES_ALIAS.get((row["brand"], name))
            if not model:
                model = next((m for m in sorted(models[brand], key=len, reverse=True)
                              if base.lower() == m.lower() or base.lower().startswith(m.lower() + " ")), None)
            if model:
                total[(brand, model)] += units
    return {key: (place, units) for place, (key, units) in enumerate(total.most_common(), 1)}


def add_voice(status, voice):
    """«одна база: Википедия» + EPA -> «подтверждено: Википедия + EPA»; a confirmed one gets the third voice."""
    if status.startswith("подтверждено"):
        return status if voice in status else f"{status} + {voice}"
    if status.startswith("одна база: Википедия"):
        return f"подтверждено: Википедия + {voice}"
    return status


# Facts typed by hand from a maker's list that the folder of VIN Check does not hold (26.12: Sportage NQ5 2022).
FACTS = os.path.join(ROOT, "data", "kr-price-facts")


def load_lists(folder):
    lists = collections.defaultdict(list)
    for path in glob.glob(os.path.join(folder, "*", "*.json")) + sorted(glob.glob(os.path.join(FACTS, "*", "*.json"))):
        item = json.load(open(path, encoding="utf8"))
        if item.get("key"):
            brand, model, gen = (item["key"].split("|") + ["", ""])[:3]
            lists[(brand, model.lower(), gen.upper())].append(item)
    return lists


def ym(text):
    """«2019-03» -> (2019, 3); «2019» -> (2019, None); else None."""
    m = re.match(r"\s*((?:19|20)\d\d)(?:[-.](\d{1,2}))?", str(text or ""))
    return (int(m.group(1)), int(m.group(2)) if m.group(2) else None) if m else None


SEOUL_FUEL = {"휘발유": "petrol", "휘발유(무연)": "petrol", "휘발유(유연)": "petrol", "경유": "diesel", "엘피지": "lpg",
              "하이브리드(휘발유+전기)": "hev", "하이브리드(경유+전기)": "hev", "전기": "ev", "수소": "fcev"}


def load_seoul():
    """New-car registrations in Seoul 2016–2021 (tools/kr_seoul_import.py): {normalized model name: rows}."""
    path = os.path.join(ROOT, "data", "kr-seoul-registrations.json")
    out = collections.defaultdict(list)
    if os.path.exists(path):
        for r in json.load(open(path, encoding="utf8"))["rows"]:
            name = re.sub(r"\(.*?\)|\s+", "", r["name"]).replace("Ⅱ", "2").replace("Ⅲ", "3")
            out[name].append({**r, "fam": SEOUL_FUEL.get(r["fuel"], "")})
    return out


def seoul_for(seoul, gen, engine):
    """Seoul registrations of the model (Korean name) and the engine's fuel."""
    keys = {k.replace("Ⅲ", "3") for k in label_keys(gen.get("native_name"))} | set(LABEL_ALIAS.get((gen["brand"], gen["model"]), set()))
    fam = fuel_family(engine.get("fuel"))
    fam = "hev" if fam == "phev" else fam
    found = []
    for name, rows in seoul.items():
        if any(name == k or (name.startswith(k) and not re.match(r"[가-힣]", name[len(k):len(k) + 1] or "x")) for k in keys if k):
            found += [r for r in rows if r["fam"] == fam]
    return found


JEJU_FUEL = {"휘발유": "petrol", "휘발유(무연)": "petrol", "휘발유(유연)": "petrol", "경유": "diesel", "엘피지": "lpg",
             "하이브리드(휘발유+전기)": "hev", "하이브리드(경유+전기)": "hev", "하이브리드(LPG+전기)": "hev", "전기": "ev"}


def load_jeju():
    """Cars registered in Jeju by name, fuel, displacement (tools/kr_jeju_import.py): {normalized name: rows}."""
    path = os.path.join(ROOT, "data", "kr-jeju-registrations.json")
    out = collections.defaultdict(list)
    if os.path.exists(path):
        for r in json.load(open(path, encoding="utf8"))["rows"]:
            name = re.sub(r"\(.*?\)|\s+", "", r["name"]).replace("Ⅱ", "2").replace("Ⅲ", "3")
            years = {int(y): n for y, n in r["years"].items()}
            # The first model year with a real share of cars, not a typo («니로 1994»).
            floor = max(2, r["cars"] // 100)
            first = min((y for y, n in years.items() if n >= floor), default=None)
            out[name].append({**r, "fam": JEJU_FUEL.get(r["fuel"], ""), "first": first})
    return out


def jeju_for(jeju, gen, engine):
    """Jeju rows of the model (Korean name), the engine's fuel and its displacement (± 15 cm³)."""
    cc = engine.get("cc")
    if not cc or fuel_family(engine.get("fuel")) == "ev":
        return []
    fam = fuel_family(engine.get("fuel"))
    fam = "hev" if fam == "phev" else fam
    keys = {k.replace("Ⅲ", "3") for k in label_keys(gen.get("native_name"))} | set(LABEL_ALIAS.get((gen["brand"], gen["model"]), set()))
    found = []
    for name, rows in jeju.items():
        if any(name == k or (name.startswith(k) and not re.match(r"[가-힣]", name[len(k):len(k) + 1] or "x")) for k in keys if k):
            found += [r for r in rows if r["fam"] == fam and abs(r["cc"] - cc) <= 15]
    return found


def phases_text(gen):
    out = []
    for ph in gen.get("phases") or []:
        out.append(f"{ph.get('name', '')} {ph.get('from') or '?'} – {ph.get('to') or 'н. в.'}")
    return "; ".join(out)


def load_b61_gens():
    """{(make, model): [{years, facelifts, seats, doors}]} — the European catalog by generation (B61)."""
    out = collections.defaultdict(dict)
    for row in csv.DictReader(open(os.path.join(ROOT, "data", "model-engines.csv"), encoding="utf-8-sig"), delimiter=";"):
        years = span(row.get("Годы (проверено)") or row.get("Годы (источник)"))
        if not years:
            continue
        g = out[(row["Марка"], row["Модель"])].setdefault(row["Поколение"], {"years": years, "facelifts": set(), "seats": set(),
                                                                            "doors": set()})
        g["facelifts"] |= {int(y) for y in re.findall(r"(?:19|20)\d\d", row.get("Рестайлинг, год") or "")}
        g["seats"] |= {int(x) for x in re.findall(r"\d+", row.get("Места") or "") if 1 < int(x) < 20}
        g["doors"] |= {int(x) for x in re.findall(r"\d", row.get("Двери") or "")}
    return {k: list(v.values()) for k, v in out.items()}


def europe_gens(b61g, brand, model, years):
    gen = span(years)
    found = []
    for make in EU_BRAND.get(brand, [brand]):
        for name in EU_NAMES.get((brand, model), [model]):
            for g in b61g.get((make, name), []):
                if gen and overlap_years(g["years"], gen) >= 2:
                    found.append(g)
    return found


def phase_status(gen, b61g, specs_pages):
    """Each facelift of the Korean phases — confirmed if the European catalog has a facelift of the same generation
    within a year, or an ultimatespecs page of the model starts within a year (its pages split at facelifts)."""
    phases = gen.get("phases") or []
    later = [ym(p.get("from")) for p in phases[1:]]
    if not phases:
        return ""
    if not later:
        return "одна база: Википедия (без рестайлинга)"
    eu_years = {y for g in europe_gens(b61g, gen["brand"], gen["model"], gen.get("years")) for y in g["facelifts"]}
    # The European catalog often keeps a facelift as its own generation row starting that year (Sportage QL
    # 2018–2021 after 2014–2016): a European generation of the model starting inside ours, not at its start.
    ours = span(gen.get("years"))
    for make in EU_BRAND.get(gen["brand"], [gen["brand"]]):
        for name in EU_NAMES.get((gen["brand"], gen["model"]), [gen["model"]]):
            for g in b61g.get((make, name), []):
                if ours and ours[0] + 1 < g["years"][0] <= ours[1] + 1:
                    eu_years.add(g["years"][0])
    names = {n.lower() for n in [gen["model"]] + US_NAMES.get((gen["brand"], gen["model"]), []) + EU_NAMES.get((gen["brand"], gen["model"]), [])}
    starts = {p["years"][0] for make in US_BRANDS.get(gen["brand"], [gen["brand"]]) for p in specs_pages.get(make, [])
              if any(p["name"] == n or p["name"].startswith(n + " ") for n in names)}
    voices = []
    for y in later:
        if not y:
            return "одна база: Википедия"
        v = set()
        if any(abs(y[0] - e) <= 1 for e in eu_years):
            v.add("справочник Европы")
        if any(abs(y[0] - st) <= 1 for st in starts) and span(gen.get("years")) and y[0] > span(gen.get("years"))[0] + 1:
            v.add("ultimatespecs")
        if not v:
            return "одна база: Википедия"
        voices.append(v)
    common = set.union(*voices)
    return "подтверждено: Википедия + " + " + ".join(sorted(common))


# Korean trim words and their Latin spelling in price lists («G90 블랙» = «Black»).
TRIM_WORDS = {"블랙": "black", "롱휠베이스": "longwheelbase", "그래파이트": "graphite", "에디션": "edition", "스포츠": "sport",
              "프레스티지": "prestige", "럭셔리": "luxury", "프리미엄": "premium", "익스클루시브": "exclusive",
              "캘리그래피": "calligraphy", "인스퍼레이션": "inspiration", "노블레스": "noblesse", "시그니처": "signature",
              "트렌디": "trendy", "모던": "modern", "스마트": "smart", "베스트셀렉션": "bestselection", "어드밴스드": "advanced",
              "슈프림": "supreme", "엘리트": "elite", "스탠다드": "standard", "퍼포먼스": "performance", "마그마": "magma",
              "그래비티": "gravity", "프레스티지블랙": "prestigeblack", "테크노": "techno", "아이코닉": "iconic",
              "에뚜알": "etoile", "에스프리알핀": "espritalpine", "레이싱": "racing", "액티브": "active", "쿠페": "coupe"}


def trim_key(text, model=""):
    t = re.sub(r"\(.*?\)", "", str(text or "")).lower()
    if model:
        t = re.sub(r"^\s*" + re.escape(model.lower()) + r"\s*", "", t)
    t = re.sub(r"\s+", "", t)
    for k, v in sorted(TRIM_WORDS.items(), key=lambda kv: -len(kv[0])):
        t = t.replace(k, v)
    return t


def trims_status(gen, listed_files):
    """Trims of Wikipedia (by phase) that the maker's price list of the generation names too (Korean or Latin)."""
    ours = [t.get("name") or "" for t in gen.get("trims_detail") or []] or list(gen.get("trims") or [])
    if not ours:
        return ""
    theirs = {trim_key(x, gen["model"]) for f in listed_files for t in f.get("trims") or []
              for x in (t.get("line_native"), t.get("line"), t.get("name_native"), t.get("name")) if x} - {""}
    if not theirs:
        return "одна база: Википедия"
    # Wikipedia groups lines by engine and period: «HG300 프라임 (이후 프리미엄) / 프리미엄 컬렉션», «Y20 럭셔리 → LPI 스마트 /
    # 모던 (장애인용)». Each line is compared on its own, with and without the leading engine word (HG300, LPI, T-GDI).
    lines = []
    for text in ours:
        for piece in re.split(r"\s*(?:/|→|,)\s*", re.sub(r"\(.*?\)", "", text)):
            piece = piece.strip()
            if piece and piece not in lines:
                lines.append(piece)
    model = gen["model"]
    hit = [x for x in lines if trim_key(x, model) in theirs or trim_key(x.split(" ", 1)[-1], model) in theirs]
    return f"подтверждено: Википедия + прайс-лист ({len(hit)} из {len(lines)} линий)" if hit else "одна база: Википедия"


def kwh(text):
    m = re.search(r"(\d{2,3}(?:\.\d)?)\s*kWh", str(text or ""), re.I)
    return float(m.group(1)) if m else None


def match_ev(engine, listed):
    """An electric car of the list: the same battery (kWh ± 1, as both names write it) and the same kind of drive —
    all-wheel or two-wheel (24.12; Kia EV3–EV9, Genesis GV60 lists of «техника»). Without the battery in our name:
    the only electric row of that drive, else no pair."""
    ours = drives(engine.get("drive"))
    name_up = (engine.get("name") or "").upper()
    awd = "AWD" in ours or bool(re.search(r"DUAL MOTOR|AWD|4WD", name_up))
    evs = [o for o in listed if fuel_family(o.get("fuel")) == "ev" or "ELECTRIC" in (o.get("name") or "").upper()]
    def o_awd(o):
        return bool({"AWD", "4WD"} & set(o.get("drives") or [])) and not ({"2WD"} & set(o.get("drives") or [])) \
            or bool(re.search(r"AWD|4WD|DUAL", (o.get("name") or "").upper()))
    kind = [o for o in evs if o_awd(o) == awd] if ours or awd else evs
    # A performance version (Ioniq 5 N, Ioniq 6 N, EV6 GT; not «GT-Line») pairs only with the same in the list.
    perf = lambda text: bool(re.search(r"(?:^|[\s,(])N(?:[\s,)]|$)|\bGT\b(?!-)", text or ""))
    kind = [o for o in kind if perf(f'{o.get("name")} {o.get("_variant", "")}') == perf(engine.get("name"))]
    ours_kwh = kwh(engine.get("name"))
    if ours_kwh:
        same = [o for o in kind if kwh(o.get("name")) and abs(kwh(o.get("name")) - ours_kwh) <= 1.0]
        ps = engine.get("ps") or (round(engine["kw"] / 0.7355) if engine.get("kw") else None)
        if ps and len(same) > 1:
            same.sort(key=lambda o: abs((o.get("power_ps") or 0) - ps))
        return same[0] if same else None
    if len(kind) != 1:
        return None
    # The only electric row of the list, but a clearly other motor (Zoe R110 against a list of the R135 only): no pair.
    ps = engine.get("ps") or (round(engine["kw"] / 0.7355) if engine.get("kw") else None)
    theirs = kind[0].get("power_ps")
    if ps and theirs and abs(theirs - ps) > 0.2 * ps:
        return None
    return kind[0]


def match(engine, listed):
    """The price list's engine of the same fuel family and displacement. Several engines of one size (Morning 1.0 MPI
    76 PS and 1.0 T-GDi 100 PS): the closest power; more than 10 % apart — not this engine (a version the current list
    no longer sells), no pair."""
    fam = fuel_family(engine.get("fuel"))
    if fam == "ev":
        return match_ev(engine, listed)
    cc = engine.get("cc")
    lt = litres(engine.get("name"))
    same = []
    for other in listed:
        if fuel_family(other.get("fuel")) != fam:
            continue
        their = other.get("cc")
        if (cc and their and abs(cc - their) <= 30) or (not cc and lt and their and abs(lt - their / 1000) <= 0.06):
            same.append(other)
    # Without power in the list, turbo or not decides between two engines of one size (Kona OS: 2.0 MPi IVT and the
    # Kona N 2.0 T-GDi; the list names «turbo», «T», «T-GDi»; diesels are all turbo) — 24.12.
    if same and fam not in ("diesel", "ev", "fcev"):
        turbo = bool(re.search(r"T-?GDI|TURBO|T-MPI|\bT\b|\d\.\dT\b", (engine.get("name") or "").upper()))
        kind = [o for o in same if bool(re.search(r"TURBO|T-?GDI|\d\.\dT\b|터보", (o.get("name") or "") .upper() + " " + (o.get("name_native") or ""))) == turbo]
        same = kind
    ps = engine.get("ps") or (round(engine["kw"] / 0.7355) if engine.get("kw") else None)
    powered = [(min(abs(ps - p) / p for p in (o.get("power_ps"), o.get("system_power_ps")) if p), o) for o in same
               if ps and (o.get("power_ps") or o.get("system_power_ps"))]
    if powered:
        # One engine, two rows (Trailblazer 1.35 FWD CVT and AWD 9AT): the row of our drive.
        ours = drives(engine.get("drive"))
        gap, best = min(powered, key=lambda x: (round(x[0], 3), not (ours & set(x[1].get("drives") or []))))
        hybrid_ice = fam in ("hev", "phev") and not best.get("system_power_ps") and best.get("power_ps", 0) < ps
        return best if gap <= 0.10 or hybrid_ice else None
    if same:
        ours = drives(engine.get("drive"))
        return sorted(same, key=lambda o: not (ours & set(o.get("drives") or [])))[0]
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vin", default=os.path.expanduser("~/.cache/autogood/vin-korea/korea"))
    args = parser.parse_args()
    wiki = asia_fixes.apply(json.load(open(WIKI, encoding="utf8"))["rows"], "korea")
    lists = load_lists(args.vin)
    epa = load_epa()
    eu = load_eu()
    ranks = sales_rank(wiki)
    b61 = load_b61()
    label = load_label(wiki)
    b61g = load_b61_gens()
    seoul = load_seoul()
    jeju = load_jeju()
    specs_pages = load_specs_pages()
    label_disputes = []
    official = {}
    official_drive = {}
    spans = collections.defaultdict(list)
    for gen in wiki:
        if span(gen.get("years")):
            spans[(gen["brand"], gen["model"])].append(span(gen.get("years")))
    rows, counts = [], collections.Counter()
    for gen in wiki:
        listed_files = lists.get((gen["brand"], gen["model"].lower(), (gen.get("generation") or "").upper()), [])
        listed = [dict(e, _variant=f.get("variant") or "") for f in listed_files for e in f.get("engines", [])]
        for engine in gen["engines"]:
            ps = engine.get("ps") or (round(engine["kw"] / 0.7355) if engine.get("kw") else None)
            kw = engine.get("kw") or (round(ps * 0.7355) if ps else None)
            other = match(engine, listed) if listed else None
            status = {"мотор": "одна база: Википедия", "мощность": "", "коробка": "", "привод": ""}
            if other:
                status["мотор"] = "подтверждено: Википедия + прайс-лист"
                their_ps = [p for p in (other.get("power_ps"), other.get("system_power_ps")) if p]
                if ps and their_ps:
                    if any(abs(ps - p) <= 0.03 * p for p in their_ps):
                        status["мощность"] = "подтверждено: Википедия + каталог"
                    elif fuel_family(engine.get("fuel")) in ("hev", "phev") and max(their_ps) < ps and not other.get("system_power_ps"):
                        # The catalog gives the combustion engine, Wikipedia the system (Sorento 1.6 T-GDi: 180 / 230).
                        status["мощность"] = f"одна база: Википедия (система); каталог — только ДВС {max(their_ps)} л.с."
                    else:
                        status["мощность"] = f"спорят: каталог {'/'.join(map(str, their_ps))} л.с."
                ours_box, their_box = gearboxes(engine.get("gearbox")), gearboxes(other.get("transmission_native"))
                if ours_box and their_box:
                    status["коробка"] = ("подтверждено: Википедия + прайс-лист" if ours_box & their_box
                                         else f"спорят: прайс-лист {other.get('transmission_native')}")
                ours_drive, their_drive = drives(engine.get("drive")), drives(" ".join(other.get("drives") or []))
                if ours_drive and their_drive:
                    # «2WD» of a price list is the axle Wikipedia names (FWD or RWD).
                    their_drive = {d for d in their_drive if d != "2WD"} | ({"FWD", "RWD"} & ours_drive if "2WD" in their_drive else set())
                    status["привод"] = ("подтверждено: Википедия + прайс-лист" if their_drive and their_drive <= ours_drive | {"AWD"} and ours_drive & their_drive
                                        else f"спорят: прайс-лист {'/'.join(other.get('drives') or [])}")
            us = epa_for(epa, gen["brand"], gen["model"], gen.get("years"), engine, spans[(gen["brand"], gen["model"])])
            if us:
                status["мотор"] = add_voice(status["мотор"], "EPA")
                ours_box = gearboxes(engine.get("gearbox"))
                us_box = {us_gearbox(r["Коробка"]) for r in us} - {""}
                if ours_box & us_box or ("1-reduction" in us_box and "1-reduction" in ours_box):
                    status["коробка"] = add_voice(status["коробка"] or "одна база: Википедия", "EPA")
                us_drive = {{"передний": "FWD", "полный": "AWD", "задний": "RWD"}.get(r["Привод"]) for r in us} - {None}
                if us_drive & drives(engine.get("drive")):
                    status["привод"] = add_voice(status["привод"] or "одна база: Википедия", "EPA")
                # Wikipedia is silent and the maker's list and the EPA agree: the value is theirs (24.12; as with the
                # Korean register below — Tahoe, Traverse, Colorado: drive not in the article).
                list_box = gearboxes((other or {}).get("transmission_native"))
                if not ours_box and list_box & us_box and not status["коробка"].startswith("подтверждено"):
                    official[id(engine)] = (other.get("transmission_native"), "не указано", "прайс-листу и EPA")
                    status["коробка"] = "подтверждено: прайс-лист + EPA"
                list_drive = drives(" ".join((other or {}).get("drives") or []))
                list_drive = {"AWD" if d == "4WD" else d for d in list_drive}
                if "2WD" in list_drive:  # «2WD» of a list is the two-wheel axle the EPA names (Kona: 2WD / AWD)
                    list_drive = (list_drive - {"2WD"}) | (us_drive & {"FWD", "RWD"})
                if not drives(engine.get("drive")) and list_drive and us_drive and list_drive & us_drive \
                        and not status["привод"].startswith("подтверждено"):
                    official_drive[id(engine)] = "/".join(sorted(list_drive & us_drive))
                    status["привод"] = "подтверждено: прайс-лист + EPA"
            us_ev = epa_ev_for(epa, gen["brand"], gen["model"], gen.get("years"), engine, spans[(gen["brand"], gen["model"])])
            if us_ev:
                us_box = {us_gearbox(r["Коробка"]) for r in us_ev} - {""}
                if us_box == {"1-reduction"}:
                    if "1-reduction" in gearboxes(engine.get("gearbox")):
                        status["коробка"] = add_voice(status["коробка"] or "одна база: Википедия", "EPA")
                    elif not engine.get("gearbox") and "1-reduction" in gearboxes((other or {}).get("transmission_native")):
                        # Wikipedia is silent; the maker's list and the EPA agree: a one-speed reduction gear.
                        official[id(engine)] = (other.get("transmission_native"), "не указано", "прайс-листу и EPA")
                        status["коробка"] = "подтверждено: прайс-лист + EPA"
                us_drive = {{"передний": "FWD", "полный": "AWD", "задний": "RWD"}.get(r["Привод"]) for r in us_ev} - {None}
                if us_drive & drives(engine.get("drive")):
                    status["привод"] = add_voice(status["привод"] or "одна база: Википедия", "EPA")
            europe = eu_for(eu, gen["brand"], gen["model"], gen.get("years"), engine, spans[(gen["brand"], gen["model"])])
            europe += b61_for(b61, gen["brand"], gen["model"], gen.get("years"), engine, spans[(gen["brand"], gen["model"])])
            for src in sorted({r["src"] for r in europe}):
                rows_src = [r for r in europe if r["src"] == src]
                status["мотор"] = add_voice(status["мотор"], src)
                if ps and fuel_family(engine.get("fuel")) not in ("hev", "phev") and any(r["kw"] for r in rows_src):
                    status["мощность"] = add_voice(status["мощность"] or "одна база: Википедия", src)
                types = {"m" if b.endswith("MT") else "a" for b in gearboxes(engine.get("gearbox"))}
                their_types = set("".join(r["box"] for r in rows_src))
                if types and their_types and types & their_types:
                    status["коробка"] = add_voice(status["коробка"] or "одна база: Википедия", src + " (тип)")
                ours_drive = drives(engine.get("drive"))
                their_drive = set("".join(r["drive"] for r in rows_src))
                if ("AWD" in ours_drive and "4" in their_drive) or (ours_drive and "AWD" not in ours_drive and their_drive == {"2"}):
                    status["привод"] = add_voice(status["привод"] or "одна база: Википедия", src)
            spec = specs_for(specs_pages, gen["brand"], gen["model"], gen.get("years"), engine, spans[(gen["brand"], gen["model"])])
            if spec:
                status["мотор"] = add_voice(status["мотор"], "ultimatespecs")
                if ps and any(abs(v["ps"] - ps) <= 0.03 * ps for v in spec):
                    status["мощность"] = add_voice(status["мощность"] or "одна база: Википедия", "ultimatespecs")
            g_span = span(gen.get("years"))
            if g_span and any(r["first"] and r["first"] <= g_span[1] + 1 and r["my_to"] >= g_span[0] - 1
                              for r in jeju_for(jeju, gen, engine)):
                # The same model name, fuel and displacement registered in Jeju in the generation's years.
                status["мотор"] = add_voice(status["мотор"], "регистры Чеджу")
            mine = [r for r in label.get((gen["brand"], gen["model"], gen.get("generation", "")), []) if label_same(r, engine)]
            if mine:
                src = "реестр Кореи"
                status["мотор"] = add_voice(status["мотор"], src)
                ours_box = gearboxes(engine.get("gearbox"))
                their_box = {b for r in mine for b in r["gearbox"]}
                speeds = {b for b in their_box if b not in ("a", "m")}
                if ours_box and speeds and ours_box & speeds:
                    status["коробка"] = add_voice(status["коробка"] or "одна база: Википедия", src)
                elif ours_box and their_box:
                    types = {"m" if b.endswith("MT") else "a" for b in ours_box}
                    theirs = {b if b in ("a", "m") else ("m" if b.endswith("MT") else "a") for b in their_box}
                    if types & theirs:
                        status["коробка"] = add_voice(status["коробка"] or "одна база: Википедия", src + " (тип)")
                    list_box = gearboxes((other or {}).get("transmission_native"))
                    # Another Wikipedia row of the same engine with that gearbox (Venue 1.6 6MT and IVT, Ray 1.0 CVT
                    # and 4AT) is another version or period, not an error of this row.
                    sibling = any(e is not engine and engine_key(e) == engine_key(engine) and gearboxes(e.get("gearbox")) & speeds
                                  for e in gen["engines"])
                    if sibling:
                        pass
                    elif speeds and list_box and list_box & speeds and not ours_box & speeds:
                        # The price list and the register — the maker and the state, the same market — agree and
                        # Wikipedia does not (Musso Q300 2.0 turbo: «6MT / 6AT» vs «자동 8단» and «8AT»): theirs.
                        official[id(engine)] = (other.get("transmission_native"), engine.get("gearbox"))
                        status["коробка"] = "подтверждено: прайс-лист + реестр Кореи"
                    elif speeds and not ours_box & speeds and not types & theirs:
                        label_disputes.append((gen["brand"], gen["model"], gen.get("generation"), engine.get("name"),
                                               engine.get("gearbox"), sorted(speeds), mine[0]["name"]))
                ours_drive = drives(engine.get("drive"))
                their_drive = {d for r in mine for d in r["drive"]}
                if ours_drive and their_drive and (their_drive & ours_drive or "2WD" in their_drive and ours_drive & {"FWD", "RWD"}):
                    status["привод"] = add_voice(status["привод"] or "одна база: Википедия", src)
                # Wikipedia is silent and the maker and the state agree: the value is theirs (Kona SX2, Palisade LX3).
                list_box = gearboxes((other or {}).get("transmission_native"))
                speeds = {b for b in their_box if b not in ("a", "m")}
                if not ours_box and speeds and list_box & speeds:
                    official[id(engine)] = (other.get("transmission_native"), "не указано")
                    status["коробка"] = "подтверждено: прайс-лист + реестр Кореи"
                list_drive = drives(" ".join((other or {}).get("drives") or []))
                if not ours_drive and their_drive and list_drive and their_drive & list_drive:
                    official_drive[id(engine)] = "/".join(sorted(list_drive & their_drive))
                    status["привод"] = "подтверждено: прайс-лист + реестр Кореи"
            asia_fixes.demote(status, engine)
            for name, value in status.items():
                if value:
                    counts[(name, value.split(":")[0])] += 1
            # Engine years: the Korean article's «from – to» of this engine, else of the generation; a second voice when
            # the same engine (as matched above) starts within a year in the US (EPA) or European registers.
            e_from = ym(engine.get("from")) or ym(gen.get("start"))
            e_to = engine.get("to") or gen.get("end")
            years_status = ""
            if engine.get("from"):
                firsts = {}
                for r in us:
                    sp = span(r["Годы"])
                    if sp:
                        firsts.setdefault("EPA", set()).add(sp[0])
                for r in europe:
                    firsts.setdefault(r["src"], set()).add(r["years"][0])
                # Seoul registrations start in 2016-01 and end in 2021-12: only a first month after the start (and a
                # last before the end) says when this fuel of the model came (left).
                for r in jeju_for(jeju, gen, engine):
                    if r["first"] and r["first"] > 1995:
                        firsts.setdefault("регистры Чеджу", set()).add(r["first"])
                for r in seoul_for(seoul, gen, engine):
                    if r["first"] > "2016-02":
                        firsts.setdefault("регистрации Сеула", set()).add(int(r["first"][:4]))
                hits = sorted(src for src, ys in firsts.items() if e_from and any(abs(e_from[0] - y) <= 1 for y in ys))
                years_status = ("подтверждено: Википедия + " + " + ".join(hits)) if hits else "одна база: Википедия"
            if engine.get("added"):
                years_status = "одна база: прайс-лист" if years_status else ""
            bodies = gen.get("bodies_detail") or []
            seats_ours = set(engine.get("seats") or []) or {x for b in bodies for x in (b.get("seats") or [])}
            seats_status = ""
            if seats_ours:
                voices = set()
                if any(g["seats"] & seats_ours for g in europe_gens(b61g, gen["brand"], gen["model"], gen.get("years"))):
                    voices.add("справочник Европы")
                reg_seats = {int(x) for r in label.get((gen["brand"], gen["model"], gen.get("generation", "")), [])
                             for x in re.findall(r"(\d+)인승", r.get("name", ""))}
                if reg_seats & seats_ours:
                    voices.add("реестр Кореи")
                list_seats = {int(x) for f in listed_files for t in f.get("trims") or [] for x in re.findall(r"\d+", str(t.get("seats") or ""))}
                if list_seats & seats_ours:
                    voices.add("прайс-лист")
                seats_status = ("подтверждено: Википедия + " + " + ".join(sorted(voices))) if voices else "одна база: Википедия"
            structure = {
                "Продажи в Корее с": gen.get("start") or "", "Продажи в Корее по": gen.get("end") or ("н. в." if gen.get("start") else ""),
                "Фазы (рестайлинги)": phases_text(gen), "Фаза версии": ", ".join(engine.get("phases") or []),
                "Годы мотора": (f"{engine.get('from') or gen.get('start') or '?'} – {e_to or 'н. в.'}") if (engine.get("from") or gen.get("start")) else "",
                "Кузов, двери, места": "; ".join(f"{b.get('body', '')} {b.get('doors') or '?'} дв., {'/'.join(map(str, b.get('seats') or [])) or '?'} мест"
                                                  for b in bodies),
                "Места версии": "/".join(map(str, sorted(seats_ours))),
                "Комплектации по фазам": "; ".join(f"{t.get('name')} ({t.get('phase') or ''} {t.get('from') or ''}–{t.get('to') or ''})".replace(" ()", "")
                                                   for t in gen.get("trims_detail") or []),
                "Особые версии": ("; ".join(f"{v.get('kind')}: {v.get('name') or ''} {v.get('engine') or ''}".strip()
                                            for v in gen.get("special_versions") or []) + ("; " if engine.get("special") else "")
                                  + (f"эта версия: {', '.join(engine['special']) if isinstance(engine['special'], list) else engine['special']}" if engine.get("special") else "")).strip("; "),
                "Модельные годы": "; ".join(f"{m.get('year')}: {m.get('changes') or ''}" for m in gen.get("model_years") or []),
                "Подтверждение: фазы": phase_status(gen, b61g, specs_pages),
                "Подтверждение: годы мотора": years_status,
                "Подтверждение: места": seats_status,
                "Подтверждение: комплектации": trims_status(gen, listed_files),
            }
            for fact in (c for f in listed_files for c in f.get("confirm") or []):
                if (fact["field"] == "коробка" and fact["version"] == engine.get("name")
                        and gearboxes(fact["value"]) & gearboxes(engine.get("gearbox"))):
                    status["коробка"] = "подтверждено: Википедия + прайс-лист"
            rows.append({**structure,
                "Марка": gen["brand"], "Модель": gen["model"], "Название (родное)": gen.get("native_name", ""),
                "Поколение": gen.get("generation", ""), "Годы": gen.get("years", ""),
                "Рестайлинг, год": ", ".join(map(str, gen.get("facelifts") or [])), "Кузов": ", ".join(gen.get("bodies") or []),
                "Версия": engine.get("name", ""), "Топливо": FUEL.get((engine.get("fuel") or "").lower(), engine.get("fuel") or ""),
                "Электрификация": ELECTRIC.get((engine.get("fuel") or "").lower(), ""),
                "Объём, см³": engine.get("cc") or (other or {}).get("cc") or "", "Мощность, л.с.": ps or "", "Мощность, кВт": kw or "",
                "Коробка": official[id(engine)][0] if id(engine) in official else engine.get("gearbox") or "", "Привод": official_drive.get(id(engine)) or engine.get("drive") or "", "Рынок": engine.get("market", ""),
                "Линии (комплектации)": "; ".join(list(gen.get("trims") or [])
                                                   + [x for f in listed_files for x in f.get("add_trims") or []]),
                "Место по продажам в Корее": ranks.get((gen["brand"], gen["model"]), ("", ""))[0],
                "Продажи в Корее 2015–2025": ranks.get((gen["brand"], gen["model"]), ("", ""))[1],
                "Подтверждение: мотор": status["мотор"], "Подтверждение: мощность": status["мощность"] or "одна база: Википедия" if ps else "",
                "Подтверждение: коробка": status["коробка"] or ("одна база: Википедия" if engine.get("gearbox") else ""),
                "Подтверждение: привод": status["привод"] or ("одна база: Википедия" if engine.get("drive") else ""),
                **({f"Подтверждение: {f}": status[f].replace("одна база: Википедия", "одна база: прайс-лист") if status[f] else
                    ("одна база: прайс-лист" if have else "")
                    for f, have in (("мощность", ps), ("коробка", engine.get("gearbox")), ("привод", engine.get("drive")))}
                   if engine.get("added") else {}),
                **({"Примечание": "Привод по прайс-листу и реестру Кореи; Википедия — не указано. " + gen.get("notes", "")}
                   if id(engine) in official_drive and id(engine) not in official else {}),
                "Второй источник": " ".join(f.get("source", "") for f in listed_files[:1]) if other else "",
                "Примечание": (f"Коробка по {(official[id(engine)] + ('прайс-листу и реестру Кореи',))[2]}; Википедия — {official[id(engine)][1]}. " if id(engine) in official else "")
                + gen.get("notes", ""), "Источник": " ".join(gen.get("sources") or []),
            })
    # A current price list describes today's phase only. A dispute where another version of the same engine in the same
    # generation agrees with the list is another period, not a dispute (Sportage NQ5 1.6 T-GDi: 7DCT before the
    # facelift, 8AT after — the facelift row matches the 2026 list; Ray 1.0 CVT of the early years).
    groups = collections.defaultdict(list)
    for row in rows:
        groups[(row["Марка"], row["Модель"], row["Поколение"], row["Топливо"], row["Объём, см³"])].append(row)
    for group in groups.values():
        for column in ("Подтверждение: коробка", "Подтверждение: привод"):
            if any(r[column].startswith("подтверждено") for r in group):
                for r in group:
                    if r[column].startswith("спорят"):
                        counts[(column.split(": ")[1], "спорят")] -= 1
                        counts[(column.split(": ")[1], "другой период")] += 1
                        r[column] = "одна база: Википедия; прайс-лист — другой период (" + r[column].split(": ", 1)[1] + ")"
    with open(OUT, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS, delimiter=";", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    # The goal of the plan: the top 30 models of the official ranking, generations on sale since 2015.
    top = {key for key, (place, _u) in ranks.items() if place <= 30}
    sel = [r for r in rows if (r["Марка"], r["Модель"]) in top and (span(r["Годы"]) or (0, 0))[1] >= 2015]
    if sel:
        share = {k: round(100 * sum(r["Подтверждение: " + k].startswith("подтверждено") for r in sel) / len(sel))
                 for k in ("мотор", "мощность", "коробка", "привод")}
        print(f"топ-30 по продажам (поколения с 2015): {len(sel)} версий, подтверждено двумя источниками, %: {share}")
    print(f"{len(wiki)} generations, {len(rows)} engines, price lists for {len(lists)} generations -> {os.path.relpath(OUT, ROOT)}")
    for key, n in sorted(counts.items()):
        print(" ", key, n)
    for item in label_disputes:
        print("  реестр Кореи — другая коробка:", *item)


if __name__ == "__main__":
    main()
