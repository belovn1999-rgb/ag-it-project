#!/usr/bin/env python3
"""Imported cars of the Korean market (B61-ASIA, docs/MODEL-ASIA.md, 2026-12-09).

Which imported versions are sold in Korea: the Korean fuel-label register (Korea Energy Agency, data.go.kr 15083023,
tools/kr_label_import.py -> data/kr-label.json) lists every certified version with the importer's name for it
(«Mercedes-Benz E 300 4MATIC», «BMW X5 xDrive40d (7/5인승)», «볼보 XC60 B5 AWD», «카이엔 E-하이브리드»). Their
technical data: the European catalog (data/model-engines.csv, B61), where each version is already checked against
two or more sources (EEA, ADAC, autocentrum, ultimatespecs …). A Korean import version = a European version of the
same model and designation, of a generation sold since 2015 (the register's period).

Matching:
  * brand — the importer (벤츠 -> Mercedes-Benz, 토요타 + «렉서스» -> Lexus, 크라이슬러 + «짚» -> Jeep …);
  * model — the longest European model name (or its Korean spelling) found in the register name;
  * version — the designation («E 300 d», «530e», «xDrive40d», «45 TFSI», «B5», «300h») when the brand uses
    designations; otherwise fuel and litres when the register name gives them («Explorer 3.0», «Touareg 3.0TDI»).
A register row with a model but no version match keeps «только модель» — the model is sold in Korea, the version is
open.

    python3 tools/build-kr-import.py -> data/model-engines-kr-import.csv
"""
import collections
import csv
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL = os.path.join(ROOT, "data", "kr-label.json")
B61 = os.path.join(ROOT, "data", "model-engines.csv")
OUT = os.path.join(ROOT, "data", "model-engines-kr-import.csv")

KOREAN = {"현대", "기아", "케이지모빌리티", "쌍용", "한국지엠", "르노코리아자동차(주)", "르노코리아 주식회사", "르노삼성"}
MAKER = {"벤츠": "Mercedes-Benz", "BMW": "BMW", "아우디": "Audi", "포르쉐": "Porsche", "토요타": "Toyota", "볼보": "Volvo",
         "폭스바겐": "Volkswagen", "MINI": "Mini", "랜드로버": "Land Rover", "혼다": "Honda", "GM": "Cadillac",
         "크라이슬러": "Chrysler", "포드": "Ford", "PSA Automobiles": "Peugeot", "테슬라코리아 유한회사": "Tesla", "닛산": "Nissan",
         "미쓰비시": "Mitsubishi", "마세라티": "Maserati", "폴스타": "Polestar", "BYD": "BYD", "스바루": "Subaru",
         "INEOS Automotive": "INEOS", "렉서스": "Lexus"}
# A maker that imports several brands: the brand by a word of the name.
NAME_BRAND = [("MINI ", "Mini"), ("렉서스", "Lexus"), ("Lexus", "Lexus"), ("짚", "Jeep"), ("Jeep", "Jeep"), ("피아트", "Fiat"), ("크라이슬러", "Chrysler"),
              ("Chrysler", "Chrysler"), ("닷지", "Dodge"), ("Lincoln", "Lincoln"), ("링컨", "Lincoln"), ("인피니티", "Infiniti"),
              ("Infiniti", "Infiniti"), ("Citroen", "Citroen"), ("시트로엥", "Citroen"), ("DS ", "DS"), ("CHEVROLET", "Chevrolet"),
              ("쉐보레", "Chevrolet"), ("지엠씨", "GMC"), ("GMC", "GMC"), ("캐딜락", "Cadillac"), ("Cadillac", "Cadillac")]
# Korean spellings of model names (the register writes many imported models in Hangul).
HANGUL = {"카이엔": "Cayenne", "파나메라": "Panamera", "마칸": "Macan", "타이칸": "Taycan", "카레라": "911", "타르가": "911",
          "박스터": "Boxster", "카이맨": "Cayman", "레인지로버 스포츠": "Range Rover Sport", "레인지로버 벨라": "Range Rover Velar",
          "레인지로버 이보크": "Range Rover Evoque", "레인지로버": "Range Rover", "디스커버리 스포츠": "Discovery Sport",
          "디스커버리": "Discovery", "디펜더": "Defender", "랭글러": "Wrangler", "그랜드 체로키": "Grand Cherokee",
          "그랜드체로키": "Grand Cherokee", "체로키": "Cherokee", "컴패스": "Compass", "레니게이드": "Renegade", "기블리": "Ghibli",
          "르반떼": "Levante", "콰트로포르테": "Quattroporte", "그레칼레": "Grecale", "그란투리스모": "Granturismo",
          "그란카브리오": "GranCabrio", "아웃랜더": "Outlander", "파제로": "Pajero", "랜서": "Lancer", "그레나디어": "Grenadier",
          "그랜드보이저": "Grand Voyager", "익스플로러": "Explorer", "토러스": "Taurus", "글래디에이터": "Gladiator",
          "머스탱": "Mustang", "몬데오": "Mondeo", "쿠가": "Kuga", "올란도": "Orlando", "500C": "500", "리릭": "LYRIQ", "이보크": "Range Rover Evoque"}
# European catalog names that differ from the importer's («C 220 d» is the C-Class: «Klasa C» in B61).
MB_CLASS = {"a": "Klasa A", "b": "Klasa B", "c": "Klasa C", "e": "Klasa E", "s": "Klasa S", "g": "Klasa G", "v": "Klasa V",
            "cla": "CLA", "cle": "CLE", "cls": "CLS", "gla": "GLA", "glb": "GLB", "glc": "GLC", "gle": "GLE", "gls": "GLS",
            "sl": "SL", "slc": "SLC", "eqa": "EQA", "eqb": "EQB", "eqc": "EQC", "eqe": "EQE", "eqs": "EQS", "amg gt": "AMG GT"}
FUEL = {"бензин": "petrol", "дизель": "diesel", "гибрид": "hev", "плагин-гибрид": "phev", "электро": "ev", "газ (LPG)": "lpg"}


SEOUL = os.path.join(ROOT, "data", "kr-seoul-registrations.json")
SEOUL_MAKER = {"메르세데스벤츠코리아(주)": "Mercedes-Benz", "비엠더블유코리아(주)": "BMW", "한국토요타자동차(주)": "Toyota",
               "폭스바겐그룹코리아 주식회사": "Volkswagen", "(주)볼보자동차코리아": "Volvo", "테슬라코리아 유한회사": "Tesla",
               "(주)재규어랜드로버코리아": "Land Rover", "포드세일즈서비스코리아(유)": "Ford", "혼다코리아(주)": "Honda",
               "스텔란티스코리아 주식회사": "Jeep", "한국닛산(주)": "Nissan", "포르쉐코리아 주식회사": "Porsche",
               "한불모터스(주)": "Peugeot", "지엠아시아퍼시픽지역본부 주식회사": "Cadillac"}
SEOUL_FUEL = {"휘발유": "petrol", "휘발유(무연)": "petrol", "경유": "diesel", "엘피지": "lpg", "하이브리드(휘발유+전기)": "hev",
              "하이브리드(경유+전기)": "hev", "전기": "ev", "수소": "fcev"}


def load_seoul():
    """Imported cars registered new in Seoul 2016–2021 (tools/kr_seoul_import.py): name, fuel, first and last month, cars.
    VW group importer sells Audi too, Jaguar Land Rover both brands, Stellantis Jeep, Peugeot … — the name decides."""
    if not os.path.exists(SEOUL):
        return []
    out = []
    for r in json.load(open(SEOUL, encoding="utf8"))["rows"]:
        if r["maker"] in SEOUL_MAKER and r["cars"] >= 1:
            out.append({"maker": r["maker"], "name": r["name"], "class": "승용차", "fuel": SEOUL_FUEL.get(r["fuel"]),
                        "seoul": (r["first"], r["last"], r["cars"])})
    return out


def norm(text):
    return re.sub(r"[^a-z0-9가-힣]+", "", (text or "").lower())


def designation(brand, text):
    """A key every catalog writes the same way: «e300d», «530e», «xdrive40d», «45tfsi», «b5», «300h»."""
    t = re.sub(r"(\d)(cc)?([a-z]\d)", r"\1 \2 \3", (text or "").lower().replace("-", " "))
    keys = set()
    if brand == "Mercedes-Benz":
        # The model is already fixed: the number and its letter («250», «300 de», «220d»); not litres («2.0»), not «4MATIC».
        t = re.sub(r"\d\.\d", " ", t)
        for m in re.finditer(r"(?:^|[^0-9.])(\d{2,3})\s?(de|d|e|h)?(?:\b|\+)", t.replace("4matic", " ")):
            keys.add(f"{m.group(1)}{m.group(2) or ''}")
    elif brand in ("BMW", "Mini"):
        for m in re.finditer(r"\b[msx]?drive\s?(\d{2})(i|d|e)\b", t):
            keys.add(f"drive{m.group(1)}{m.group(2)}")
        for m in re.finditer(r"\b(m?\d{3})l?(i|d|e)\b", t):
            keys.add(f"{m.group(1)}{m.group(2)}")
        for m in re.finditer(r"\b(m\d{1,2}i?|m\d0[id])\b", t):
            keys.add(m.group(1))
    elif brand == "Audi":
        for m in re.finditer(r"\b(\d{2})\s?(tfsi|tdi)\s?(e)?\b", t):
            keys.add(f"{m.group(1)}{m.group(2)}{m.group(3) or ''}")
        for m in re.finditer(r"\b(rs\s?q?\d|sq\d|s\d)\b", t):
            keys.add(m.group(1).replace(" ", ""))
    elif brand in ("Volvo", "Polestar"):
        for m in re.finditer(r"(?:^|[^a-z])([btdp]\d)(?![0-9])", t):
            keys.add(m.group(1))
    elif brand == "Lexus":
        # «ES300h», «ES 300h», and the catalog's «ES Sedan 300h» / «NX SUV 2.5 350h» (the number alone).
        for m in re.finditer(r"(?:\b[a-z]{2}\s?|\s|^)(\d{3})\s?(h\+?|e|t)?\b", t):
            keys.add(f"{m.group(1)}{m.group(2) or ''}")
    return keys


WORDS = {"터보": "turbo", "카브리올레": "cabrio", "컨버터블": "cabrio", "쿠페": "coupe", "하이브리드": "hybrid", "타르가": "targa",
         "카레라": "carrera", "디젤": "diesel", "스포츠": "sport", "convertible": "cabrio", "cabriolet": "cabrio"}
NOISE = {"the", "new", "all", "더", "뉴", "올", "seater", "seats", "인승", "inch", "tire", "awd", "4wd", "2wd", "rwd", "fwd",
         "4matic", "xdrive", "quattro", "all4", "4motion", "suv", "mini", "bmw", "e"}


def trim_words(text, model):
    """Trim words a register name and a catalog version share: «911 터보 S 카브리올레» -> {turbo, s, cabrio}."""
    t = (text or "").lower()
    for k, v in WORDS.items():
        t = t.replace(k, f" {v} ")
    t = t.replace("john cooper works", " jcw ").replace("e-hybrid", " ehybrid ").replace("/", " ")
    # Equipment packs are not versions: «X5 xDrive40d M-pack» is not the X5 M.
    t = re.sub(r"m[\s-]?(pack|pakiet|sport|paket|package|technic)\w*", " ", t)
    for part in model.lower().split():
        t = re.sub(r"(?<![a-z0-9])" + re.escape(part) + r"(?![a-z0-9])", " ", t)
    words = set(re.findall(r"[a-z][a-z0-9]*|\d[a-z]+", t))
    return words - NOISE


def fuel_of(text):
    """The fuel a name says: «2.0TDI», «BlueHDi», «220 d», «디젤» — diesel; «4xe», «E-Hybrid», «plug-in» — plug-in hybrid."""
    t = (text or "").lower()
    if re.search(r"4xe|e-?hybrid|plug|phev|recharge|\d{2,3}\s?e\b|\d{2}\s?tfsi\s?e|\d{3}e\b|t8\b", t):
        return "phev"
    if re.search(r"tdi|hdi|crd|dci|diesel|디젤|\d{2,3}\s?d\b|\d{3}d\b|drive\d{2}d|\bd[345]\b|multijet|ecoblue", t):
        return "diesel"
    if re.search(r"hybrid|하이브리드|\d{3}h\b|\bhev\b", t):
        return "hev"
    if re.search(r"\bev\b|electric|일렉트릭|kwh|eq[abces]|\bi[x3-7]\b|taycan|타이칸|model [3sxy]|polestar|e-tron", t):
        return "ev"
    return None


def awd(text):
    return bool(re.search(r"4matic|xdrive|quattro|awd|4wd|all4|4motion|4x4|사륜", (text or "").lower()))


def litres(text):
    m = re.search(r"(?<![\d.])(\d\.\d)\s?(?:l|t|tdi|tsi|tfsi|gdi|ecoboost|v6|v8|\b|$|[가-힣])", (text or "").lower())
    return float(m.group(1)) if m else None


def load_b61():
    out = collections.defaultdict(list)
    for row in csv.DictReader(open(B61, encoding="utf-8-sig"), delimiter=";"):
        years = row.get("Годы версии") or row.get("Годы (проверено)") or row.get("Годы (источник)") or ""
        found = [int(y) for y in re.findall(r"(?:19|20)\d\d", years)]
        end = found[-1] if len(found) > 1 else (2026 if found else 0)
        if end < 2014:
            continue
        out[(row["Марка"], row["Модель"])].append(row)
    return out


AUDI_WORDS = re.compile(r"\b(a[1-8]|q[2-8]|s[3-8]|rs ?\d|r8|tt|e-tron|sq\d)\b", re.I)


def brand_of(row):
    name = row["name"]
    if row.get("seoul"):
        if row["maker"] == "폭스바겐그룹코리아 주식회사" and (AUDI_WORDS.search(name) or "아우디" in name or "audi" in name.lower()):
            return "Audi"
        if row["maker"] == "(주)재규어랜드로버코리아" and ("재규어" in name or "jaguar" in name.lower() or re.search(r"\b[xef]-?pace|xe|xf|xj|f-type", name.lower())):
            return "Jaguar"
        if row["maker"] == "포드세일즈서비스코리아(유)" and ("링컨" in name or "lincoln" in name.lower()):
            return "Lincoln"
        if row["maker"] == "한국토요타자동차(주)" and ("렉서스" in name or "lexus" in name.lower() or re.match(r"\s*(ES|NX|RX|UX|LS|IS|LC|RC|LX|GS|CT)\s?\d", name)):
            return "Lexus"
        if row["maker"] == "한국닛산(주)" and ("인피니티" in name or "infiniti" in name.lower() or re.match(r"\s*Q[X\d]", name)):
            return "Infiniti"
        if row["maker"] == "스텔란티스코리아 주식회사":
            for word, brand in NAME_BRAND:
                if word.lower() in name.lower():
                    return brand
            if re.search(r"peugeot|푸조|\b[2-5]008\b|\b[23]08\b|\b508\b", name, re.I):
                return "Peugeot"
            return "Jeep"
        if row["maker"] == "한불모터스(주)":
            if re.search(r"\bds\s?\d|citro", name, re.I):
                return "DS" if re.search(r"\bds\s?\d", name, re.I) else "Citroen"
            return "Peugeot"
    for word, brand in NAME_BRAND:
        if word.lower() in name.lower():
            return brand
    if row.get("seoul"):
        return SEOUL_MAKER.get(row["maker"])
    for word, brand in NAME_BRAND:
        if word.lower() in name.lower():
            return brand
    if re.match(r"\s*DS\s?\d", name):
        return "DS"
    return MAKER.get(row["maker"])


def model_of(brand, name, models):
    low = name.lower()
    if brand == "Mercedes-Benz":
        m = re.search(r"\b(amg gt|cla|cle|cls|gla|glb|glc|gle|gls|eqa|eqb|eqc|eqe|eqs|slc|sl|a|b|c|e|s|g|v)\s?\d{2,3}", low)
        if m and MB_CLASS.get(m.group(1)) in models:
            return MB_CLASS[m.group(1)]
        m = re.search(r"\b(amg gt|eqa|eqb|eqe|eqs|g)\b", low)
        if m and MB_CLASS.get(m.group(1)) in models:
            return MB_CLASS[m.group(1)]
    if brand == "BMW":
        m = re.search(r"\b(i?x\d|z4|xm|i\d)\b", low)
        if m:
            key = m.group(1).upper().replace("IX", "iX") if m.group(1).startswith("i") else m.group(1).upper()
            key = {"I4": "i4", "I5": "i5", "I7": "i7"}.get(key, key)
            if key in models:
                return key
        m = re.search(r"\bm?(\d)\d{2}l?[ide]\b|\bm(\d)\b", low)
        if m:
            series = f"Seria {m.group(1) or m.group(2)}"
            if series in models:
                return series
    for korean, latin in sorted(HANGUL.items(), key=lambda kv: -len(kv[0])):
        if korean in name and latin in models:
            return latin
    # «XC90T8», «S90B5», «V90CCB5», «NX350h»: the model glued to the version.
    low = re.sub(r"(\d)(cc)?([a-z]\d)", r"\1 \2 \3", low.replace("-", " ").replace("rav4", "rav 4"))
    if brand == "Audi":
        m = re.search(r"\b(?:rs\s?|s)(q?\d)\b", low)
        if m:
            base = ("Q" if m.group(1).startswith("q") else "A") + m.group(1)[-1]
            if base in models:
                return base
        if re.search(r"\brs e tron gt\b", low) and "e-tron GT" in models:
            return "e-tron GT"
    if brand == "DS":
        m = re.search(r"ds\s?(\d)", low)
        for model in models:
            if m and model.replace(" ", "").lower().startswith("ds" + m.group(1)):
                return model
    best = None
    for model in models:
        pattern = re.escape(model.lower().replace("-", " "))
        tail = r"(?![a-z])" if re.fullmatch(r"[A-Za-z]{2,3}", model) else r"(?![a-z0-9])"
        if re.search(r"(?<![a-z0-9])" + pattern + tail, low):
            if not best or len(model) > len(best):
                best = model
    return best


US = os.path.join(ROOT, "data", "model-engines-us.csv")
US_FUEL = {"бензин": "petrol", "дизель": "diesel", "гибрид": "hev", "плагин-гибрид": "phev", "электро": "ev"}


def load_us():
    """US models (EPA) of model years 2015+, for imports the European catalog does not know (Cadillac, Lincoln, Atlas)."""
    out = collections.defaultdict(list)
    if not os.path.exists(US):
        return out
    for row in csv.DictReader(open(US, encoding="utf-8-sig"), delimiter=";"):
        found = [int(y) for y in re.findall(r"(?:19|20)\d\d", row["Годы"])]
        end = found[-1] if len(found) > 1 or "н. в." in row["Годы"] else (found[0] if found else 0)
        if end >= 2015:
            out[row["Марка"]].append(row)
    return out


def us_match(us, brand, name):
    """The EPA rows of the same model (longest name found), litres ± 0.05 if the register gives them, fuel, drive."""
    low = re.sub(r"[-_]", " ", name.lower())
    models = {r["Модель"] for r in us.get(brand, [])}
    best = None
    for model in models:
        if re.search(r"(?<![a-z0-9])" + re.escape(model.lower().replace("-", " ")) + r"(?![a-z0-9])", low):
            if not best or len(model) > len(best):
                best = model
    if not best:
        return None, []
    rows = [r for r in us[brand] if r["Модель"] == best]
    litre, fuel = litres(name), fuel_of(name)
    if litre:
        rows = [r for r in rows if r["Объём, л"] and abs(float(r["Объём, л"]) - litre) <= 0.05]
    if fuel:
        rows = [r for r in rows if US_FUEL.get(r["Топливо"]) == fuel]
    if awd(name):
        rows = [r for r in rows if r["Привод"] == "полный"] or rows
    elif re.search(r"\b(fwd|2wd|rwd)\b", low):
        rows = [r for r in rows if r["Привод"] != "полный"] or rows
    return best, rows


def main():
    label = json.load(open(LABEL, encoding="utf8"))["rows"]
    b61 = load_b61()
    us = load_us()
    by_brand = collections.defaultdict(set)
    for brand, model in b61:
        by_brand[brand].add(model)
    rows, counts = [], collections.Counter()
    for reg in label + load_seoul():
        if reg["maker"] in KOREAN or reg["class"] != "승용차":
            continue
        brand = brand_of(reg)
        if not brand:
            continue
        counts["rows"] += 1
        model = model_of(brand, reg["name"], by_brand.get(brand, set()))
        if not model:
            us_model, us_rows = us_match(us, brand, reg["name"])
            if us_rows:
                counts["EPA"] += 1
                rows.append({"brand": brand, "reg": reg, "model": us_model, "match": "по реестру США (EPA)", "versions": [],
                             "us": us_rows})
                continue
            counts["no model"] += 1
            rows.append({"brand": brand, "reg": reg, "model": "", "match": "нет модели в справочнике Европы", "versions": []})
            continue
        versions = b61[(brand, model)]
        fuel = fuel_of(reg["name"]) or (reg.get("fuel") if reg.get("seoul") and reg.get("fuel") != "hev" else None)
        if fuel:
            # «Plug-in» and «hybrid» of the register are what the catalog calls «плагин-гибрид» / «гибрид»; a petrol
            # mild hybrid is «бензин» in the catalog.
            same = [v for v in versions if FUEL.get(v["Топливо"]) == fuel]
            versions = same or versions
        keys = designation(brand, reg["name"])
        how = ""
        if keys:
            hit = [v for v in versions if keys & designation(brand, v["Версия"])]
            if hit and awd(reg["name"]) and any(awd(v["Версия"]) or v["Привод"] == "полный" for v in hit):
                hit = [v for v in hit if awd(v["Версия"]) or v["Привод"] == "полный"]
            if hit:
                how = "по обозначению"
        if not how:
            mine = trim_words(reg["name"], model)
            if mine:
                hit = [v for v in versions if mine <= trim_words(v["Версия"], model)]
                if "suv" in reg["name"].lower() and any("suv" in v["Версия"].lower() for v in hit):
                    hit = [v for v in hit if "suv" in v["Версия"].lower()]
                how = "по названию версии" if hit else ""
        if not how:
            litre = litres(reg["name"])
            hit = [v for v in versions if litre and v["Объём, л"] and abs(float(v["Объём, л"].replace(",", ".")) - litre) <= 0.05
                   and (fuel or "petrol") == FUEL.get(v["Топливо"])] if litre else []
            how = "по объёму" if hit else ""
        if not how:
            hit = []
            how = "только модель"
        if reg.get("seoul") and hit:
            # A Seoul registration has its months: only the catalog versions on sale then (± 1 year).
            first, last = int(reg["seoul"][0][:4]), int(reg["seoul"][1][:4])

            def years_of(v):
                ys = [int(y) for y in re.findall(r"(?:19|20)\d\d", v.get("Годы версии") or v.get("Годы (проверено)") or "")]
                return (ys[0], ys[-1] if len(ys) > 1 else 2026) if ys else None
            dated = [v for v in hit if years_of(v) and years_of(v)[0] <= last + 1 and years_of(v)[1] >= first - 1]
            if dated:
                hit = dated
            else:
                hit, how = [], "только модель"
        counts[how] += 1
        rows.append({"brand": brand, "reg": reg, "model": model, "match": how, "versions": hit})
    with open(OUT, "w", encoding="utf-8-sig", newline="") as handle:
        cols = ["Марка", "Модель", "Название в Корее (реестр)", "Сопоставление", "Поколение", "Версия Европы", "Топливо",
                "Объём, см³", "Мощность, кВт", "Мощность, л.с.", "Коробка", "Привод", "Годы версии", "Места в Корее",
                "Подтверждение: мотор", "Подтверждение: коробка", "Подтверждение: привод", "Регистрации в Сеуле с",
                "Регистрации в Сеуле по", "Машин в Сеуле 2016–2021", "Источник"]
        writer = csv.DictWriter(handle, cols, delimiter=";", lineterminator="\n")
        writer.writeheader()
        seen = set()
        for r in rows:
            seats = re.search(r"(\d(?:/\d)*)인승", r["reg"]["name"])
            se = r["reg"].get("seoul")
            base = {"Марка": r["brand"], "Модель": r["model"], "Название в Корее (реестр)": r["reg"]["name"],
                    "Сопоставление": r["match"], "Места в Корее": seats.group(1) if seats else "",
                    "Регистрации в Сеуле с": se[0] if se else "", "Регистрации в Сеуле по": se[1] if se else "",
                    "Машин в Сеуле 2016–2021": se[2] if se else "",
                    "Источник": "регистрации Сеула (data.seoul.go.kr OA-22359)" if se else "реестр Кореи KEA (data.go.kr 15083023)"}
            for u in r.get("us", []):
                key = (r["reg"]["name"], bool(se), u["Версия"], u["Годы"])
                if key in seen:
                    continue
                seen.add(key)
                writer.writerow({**base, "Версия Европы": "США: " + u["Версия"], "Топливо": u["Топливо"],
                                 "Объём, см³": round(float(u["Объём, л"]) * 1000) if u["Объём, л"] else "",
                                 "Коробка": u["Коробка"], "Привод": u["Привод"], "Годы версии": u["Годы"],
                                 "Подтверждение: мотор": "подтверждено: EPA + " + ("регистрации Сеула" if se else "реестр Кореи") + " (продаётся)",
                                 "Подтверждение: коробка": "одна база: EPA", "Подтверждение: привод": "одна база: EPA",
                                 "Источник": base["Источник"] + "; EPA fueleconomy.gov (data/model-engines-us.csv)"})
            if not r["versions"] and not r.get("us"):
                writer.writerow(base)
                continue
            for v in r["versions"]:
                key = (r["reg"]["name"], bool(se), v["Поколение"], v["Версия"], v["Мощность, кВт"])
                if key in seen:
                    continue
                seen.add(key)
                writer.writerow({**base, "Поколение": v["Поколение"], "Версия Европы": v["Версия"], "Топливо": v["Топливо"],
                                 "Объём, см³": v["Объём, см³"], "Мощность, кВт": v["Мощность, кВт"],
                                 "Мощность, л.с.": v["Мощность, л.с."], "Коробка": v["Коробка"], "Привод": v["Привод"],
                                 "Годы версии": v["Годы версии"],
                                 "Подтверждение: мотор": v["Подтверждение: мотор"] + " + " + ("регистрации Сеула" if se else "реестр Кореи") + " (продаётся)",
                                 "Подтверждение: коробка": v["Подтверждение: коробка"],
                                 "Подтверждение: привод": v["Подтверждение: привод"],
                                 "Источник": base["Источник"] + "; справочник Европы: " + v["Источник"]})
    print(dict(counts), "->", os.path.relpath(OUT, ROOT))
    miss = collections.Counter((r["brand"], r["model"] or r["reg"]["name"][:30]) for r in rows if r["match"] in ("только модель", "нет модели в справочнике Европы"))
    for k, n in miss.most_common(40):
        print("  ", k, n)


if __name__ == "__main__":
    main()
