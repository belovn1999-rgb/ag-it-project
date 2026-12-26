#!/usr/bin/env python3
"""Market catalog for the platform: data/model-engines-kr(-import).csv and -cn.csv into the `model-specs` shape.

    python3 tools/build-market-catalog.py            # writes data/markets/{korea,china}/*.json

Models: the first wave (FIRST) and the top-30 of each market by the sales rank column of the base.

Shape of one model (the platform's `Catalog::spec()`):
  gens     [code, phase (pre / fl / fl2 / all), year from, year to (null = still made), model name, facelift year]
  versions [gen index, fuel, cc, hp, kW, gearbox a / m / '', drive f / r / 4 / '', mild hybrid since (0 = no),
            series engine, seats, engine from, engine to]
  trims    [year from, year to, lines, sport lines, special editions]
  bodies   [gen index, body types, doors from, to, seats from, to, sliding door]
Extra keys the platform does not read: native, aliases, keys (parallel to gens), proof (parallel to versions), notes.
Nothing is invented: unknown is '' / 0 / null, and a generation with unknown seats has no `bodies` entry
(the platform would read a missing number as 0 seats). Its body type is kept in `notes`.
"""

import collections
import csv
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "markets")
_spec = importlib.util.spec_from_file_location("cn_catalog", os.path.join(ROOT, "tools", "build-cn-catalog.py"))
cn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cn)
DATE = "2026-12-26"

# Models of the first wave: (make, our model name in the source, extra names for search). Preface and Coolray are
# outside the top-30 and stay because the owner named them.
FIRST = {
    "korea": [("Kia", "Sportage", []), ("Kia", "Sorento", []), ("Kia", "Seltos", []), ("Hyundai", "Tucson", []),
              ("Hyundai", "Santa Fe", [])],
    "china": [("Geely", "Preface", ["Xing Rui", "Xingrui"]), ("Geely", "Xingyue L", []), ("Geely", "Coolray", ["Binyue"]),
              ("Changan", "CS75 Plus", []), ("Haval", "H6", [])],
}
RANK = {"korea": "Место по продажам в Корее", "china": "Место по продажам в Китае (оценка)"}
TOP = 30
MAKE_NATIVE = {"Kia": "기아", "Hyundai": "현대", "Genesis": "제네시스", "KG Mobility": "KG 모빌리티", "Geely": "吉利",
               "Changan": "长安", "Haval": "哈弗", "BYD": "比亚迪", "Chery": "奇瑞", "Toyota": "丰田", "Volkswagen": "大众",
               "Honda": "本田", "Nissan": "日产", "Aito": "问界", "Wuling": "五菱", "Audi": "奥迪", "Li Auto": "理想"}
# «2WD» is the front wheels of a transverse car and the rear wheels of the others; for a model in neither set it
# stays unknown.
FRONT_BASED = {"Sportage", "Sorento", "Seltos", "Tucson", "Santa Fe", "Grandeur", "Carnival", "Avante", "Sonata", "K5",
               "Morning", "Ray", "Palisade", "Tivoli", "K3", "Kona", "K7", "Niro", "K8", "Casper", "Torres", "Venue"}
REAR_BASED = {"Bongo III", "G80", "G90", "GV70", "GV80", "Mohave", "Ioniq 5", "Rexton", "Korando Sports",
              "Rexton Sports / Rexton Sports Khan"}
# A source model that holds two series: rows whose native name says so become a model of their own.
SPLIT = {("Changan", "CS75 Plus"): ("pre-Plus", "CS75", "CS75")}
FUEL = {"бензин": "petrol", "petrol": "petrol", "дизель": "diesel", "diesel": "diesel", "гибрид": "hybrid_petrol",
        "plug-in гибрид": "plugin", "EREV (электро с генератором)": "plugin", "электро": "electric",
        "газ (LPG)": "lpg"}
PHASE = {"до рестайлинга": "pre", "рестайлинг": "fl", "второй рестайлинг": "fl2", "2-й рестайлинг": "fl2"}
ROMAN = {"first": "I", "second": "II", "third": "III", "fourth": "IV", "fifth": "V"}
BODY = [("suv", "suv"), ("crossover", "suv"), ("sedan", "limousine"), ("hatchback", "hatchback"), ("wagon", "estate"),
        ("estate", "estate"), ("mpv", "van_minibus"), ("van", "van_minibus"), ("pickup", "pickup"), ("coupe", "coupe"),
        ("convertible", "cabrio"), ("truck", "other")]
DOORS = {"suv": 5, "limousine": 4, "hatchback": 5, "estate": 5, "van_minibus": 5}


def read(name):
    with open(os.path.join(DATA, name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def number(text):
    m = re.search(r"\d+", (text or "").replace(" ", ""))
    return int(m.group()) if m else 0


def boxes(text):
    """'a', 'm' or both, as the gearbox text says; [''] when it says neither."""
    t = text or ""
    found = []
    if re.search(r"(?<![A-Za-z])\d?MT(?![A-Za-z])|manual|手动|수동", t, re.I):
        found.append("m")
    if re.search(r"(AT|DCT|CVT|DHT|IVT|AMT)(?![a-z])|automatic|自动|自一体|双离合|无级|多模|자동|단일", t, re.I):
        found.append("a")
    return found or [""]


def drives(text, model):
    t = text or ""
    found = []
    if re.search(r"FWD|前驱|전륜", t) or ("2WD" in t and model in FRONT_BASED):
        found.append("f")
    if re.search(r"RWD|后驱", t) or ("2WD" in t and model in REAR_BASED):
        found.append("r")
    if re.search(r"AWD|4WD|四驱|사륜", t):
        found.append("4")
    return found or [""]


def combos(gearbox, drive, model, phase, span):
    """(gearbox, drive, span) of one phase. A source's note limits them: «6MT/6AT (pre-facelift), 8AT (facelift)»,
    «6MT/4AT (4WD — 6MT)», «FWD (4WD с 2012-07)»."""
    text = gearbox or ""
    if "(pre-facelift)" in text or "(facelift)" in text:
        other = "(facelift)" if phase == "pre" else "(pre-facelift)" if phase.startswith("fl") else None
        parts = re.split(r"[;,](?![^()]*\))", text)
        text = ", ".join(p for p in parts if not other or other not in p)
    awd_only = re.search(r"\(4WD\s*[—–-]\s*([^)]*)\)", text)
    awd_since = re.search(r"\(4WD с (\d{4})", drive or "")
    out = []
    for d in drives(drive, model):
        own = span
        if d == "4" and awd_since:
            since = int(awd_since.group(1))
            if own[1] is not None and own[1] <= since:
                continue
            own = (max(own[0] or since, since), own[1])
        source = awd_only.group(1) if d == "4" and awd_only else re.sub(r"\([^()]*4WD[^()]*\)", "", text)
        mine = boxes(source)
        # «6MT/6AT» with «FWD/AWD» does not say that the manual came with all-wheel drive: its drive stays unknown.
        unproven = d == "4" and len(set(mine)) > 1 and len(drives(drive, model)) > 1
        out += [(box, "" if unproven and box == "m" else d, own) for box in mine]
    return out


def years(text):
    """(from, to) of «2021–», «2010–2015», «2022-07 – 2025-12», «2026-01 – н. в.», «Production 2017–present»."""
    t = text or ""
    low = t.lower()
    if "production " in low:
        t = t[low.index("production ") + len("production "):]
    m = re.search(r"((?:19|20)\d\d)(?:-\d\d)?\s*(?:([–—-])\s*(?:((?:19|20)\d\d)(?:-\d\d)?|present|н\. в\.)?)?", t)
    if not m:
        return None, None
    return int(m.group(1)), int(m.group(3)) if m.group(3) else None


def phases(text):
    """«до рестайлинга 2021-07 – 2024-11; рестайлинг 2024-11 – н. в.» → [(pre, 2021, 2024), (fl, 2024, None)]."""
    out = []
    for part in (text or "").split(";"):
        m = re.match(r"\s*(до рестайлинга|второй рестайлинг|рестайлинг)\s+(.*)", part)
        if m:
            out.append((PHASE[m.group(1)], *years(m.group(2))))
    return out


def gen_code(model, generation):
    """«NQ5» → «Sportage NQ5», «third generation (…)» → «H6 III», «FS21 (Preface L Plus; 2026)» → «Preface FS21»."""
    head = generation.split(" (")[0].strip()
    word = head.lower().split(" ")[0] if head else ""
    if word in ROMAN:
        return f"{model} {ROMAN[word]}"
    if head == model or head.startswith(model + " "):  # «K3 YD» is already named after the model
        return head
    return f"{model} {head}".strip()


def clip(a, b, c, d):
    """Intersection of two year ranges (None = still running); None when they do not meet."""
    low = max(x for x in (a, c) if x is not None) if (a or c) else None
    highs = [x for x in (b, d) if x is not None]
    high = min(highs) if highs else None
    return None if low and high and low > high else (low, high)


def body_types(text):
    low = (text or "").lower()
    found = [code for word, code in BODY if word in low]
    if "suv" in found:  # «SUV, coupe SUV» is one kind of body, not a coupé.
        found = [c for c in found if c != "coupe"]
    return list(dict.fromkeys(found))


def seat_span(text):
    nums = [int(n) for m in re.findall(r"([\d/]+) мест", text or "") for n in m.split("/") if n]
    return (min(nums), max(nums)) if nums else None


def trim_names(text):
    """Trim line names as the maker writes them in Latin letters; Chinese-only and Korean-only names stay."""
    names = []
    text = re.sub(r"\([^()]*\)", "", text or "")
    for part in re.split(r"[;,]| / ", text):
        name = part.strip()
        if name and name not in names:
            names.append(name)
    return names


def split_trims(names):
    sport = [n for n in names if re.search(r"(?i)\b(X[- ]Line|N[- ]Line|GT[- ]Line)\b", n)]
    special = [n for n in names if n not in sport and re.search(r"(?i)edition|black|版.*版|典藏", n)]
    return [n for n in names if n not in sport and n not in special], sport, special


def import_rows(rows):
    """model-engines-kr-import.csv (imported cars sold in Korea) as rows of the main table."""
    return [{
        "Марка": r["Марка"], "Модель": r["Модель"], "Название (родное)": r.get("Название в Корее (реестр)", ""),
        "Поколение": r.get("Поколение", ""), "Годы": r.get("Годы версии", ""), "Версия": r.get("Версия Европы", ""),
        "Топливо": r.get("Топливо", ""), "Электрификация": "", "Объём, см³": r.get("Объём, см³", ""),
        "Мощность, л.с.": r.get("Мощность, л.с.", ""), "Мощность, кВт": r.get("Мощность, кВт", ""),
        "Коробка": r.get("Коробка", ""), "Привод": r.get("Привод", ""), "Рынок": "KR", "Годы мотора": r.get("Годы версии", ""),
        "Подтверждение: мотор": r.get("Подтверждение: мотор", ""), "Подтверждение: коробка": r.get("Подтверждение: коробка", ""),
        "Подтверждение: привод": r.get("Подтверждение: привод", ""),
    } for r in rows]


def model_spec(model, rows, aliases=()):
    by_gen = collections.OrderedDict()
    for r in rows:
        by_gen.setdefault(r["Поколение"], []).append(r)

    gens, keys, names = [], {}, []
    ordered = sorted(by_gen, key=lambda g: -(years(by_gen[g][0]["Годы"])[0] or 0))
    for generation in ordered:
        first = by_gen[generation][0]
        start, end = years(first["Годы"])
        lift = number(first.get("Рестайлинг, год")) or None
        listed = phases(first.get("Фазы (рестайлинги)"))
        code = gen_code(model, generation)
        # What the portals' name tables join on (agreed with «Азия: порталы», 26.12): the three columns of the base,
        # word for word; both phases of a generation carry the same key, the phase and year are in `gens`.
        key = " > ".join([first["Марка"], first["Модель"], generation])
        names += [key] * (len(listed) if len(listed) > 1 else 1)
        if len(listed) > 1:
            for phase, a, b in reversed(listed):
                keys.setdefault(generation, []).append((len(gens), phase, a, b))
                gens.append([code, phase, a, b, model, None])
        else:
            a, b = (listed[0][1], listed[0][2]) if listed else (start, end)
            keys[generation] = [(len(gens), "all", a, b)]
            gens.append([code, "all", a, b, model, lift])

    versions = {}
    notes = {"skipped": [], "bodies_without_seats": []}
    for generation in ordered:
        for r in by_gen[generation]:
            fuel = FUEL.get(r["Топливо"])
            if not fuel:
                notes["skipped"].append(f"{r['Версия']} ({r['Топливо']}: у формы нет такого топлива)")
                continue
            motor_from, motor_to = years(r.get("Годы мотора")) if r.get("Годы мотора") else (None, None)
            own = [PHASE[p.strip()] for p in (r.get("Фаза версии") or "").split(",") if p.strip() in PHASE]
            targets = [k for k in keys[generation] if k[1] == "all" or not own or k[1] in own] or keys[generation]
            placed = []
            for index, _, a, b in targets:
                span = clip(motor_from, motor_to, a, b) if motor_from else (None, None)
                if span is not None:
                    placed.append((index, span))
            if not placed:  # the engine's years lie outside every phase: keep it on the phase the list names
                placed = [(targets[0][0], (motor_from, motor_to))]
            mild = (motor_from or gens[placed[0][0]][2] or 0) if r.get("Электрификация") == "MHEV" else 0
            proof = {name: r.get(f"Подтверждение: {ru}", "").startswith("подтверждено")
                     for name, ru in (("engine", "мотор"), ("power", "мощность"), ("gearbox", "коробка"), ("drive", "привод"))}
            for index, span in placed:
                phase, start = gens[index][1], gens[index][2]
                for box, drive, own_span in combos(r["Коробка"], r["Привод"], model, phase,
                                                   (span[0] or (start if "(4WD с" in r["Привод"] else None), span[1])):
                    row = (index, fuel, number(r["Объём, см³"]), number(r["Мощность, л.с."]),
                           number(r["Мощность, кВт"]), box, drive, mild, "", "", own_span[0], own_span[1])
                    old = versions.get(row)
                    if old is None:
                        versions[row] = dict(proof, names=[r["Версия"]])
                    else:  # two source rows make one line: a field is proven only if both are
                        for name in proof:
                            old[name] = old[name] and proof[name]
                        if r["Версия"] not in old["names"]:
                            old["names"].append(r["Версия"])
    order = sorted(versions, key=lambda v: (v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[10] or 0, v[11] or 9999))

    trims, bodies = [], []
    for generation in ordered:
        first = by_gen[generation][0]
        lines = trim_names(first.get("Линии (комплектации)"))
        start, end = years(first["Годы"])
        if lines:
            trims.append([start, end, *split_trims(lines)])
        types = body_types(first.get("Кузов"))
        seats = seat_span(first.get("Кузов, двери, места"))
        for index, *_ in keys[generation]:
            if types and seats and types[0] in DOORS:
                bodies.append([index, types, DOORS[types[0]], DOORS[types[0]], seats[0], seats[1], 0])
        if types and not seats:
            notes["bodies_without_seats"].append({"gen": gen_code(model, generation), "types": types})

    # The name most rows carry: a newest generation may be written with the make («吉利星瑞» for «星瑞»).
    natives = collections.Counter(r.get("Название (родное)", "") for r in rows if r.get("Название (родное)"))
    native = natives.most_common(1)[0][0] if natives else ""
    return {"native": native, "aliases": list(aliases), "keys": names, "gens": gens, "versions": [list(v) for v in order],
            "trims": trims, "bodies": bodies, "proof": [versions[v] for v in order], "notes": notes}


def hybrid_power(row):
    """China: Wikipedia writes now the engine, now the motor, now the system for a hybrid. A hybrid's power is shown
    only when a Chinese source confirms it — then it is the combustion engine's."""
    if not re.search(r"гибрид|EREV", row["Топливо"]) or re.search(r"таблица|Китая", row.get("Подтверждение: мощность") or ""):
        return row
    return dict(row, **{"Мощность, л.с.": "", "Мощность, кВт": ""})


def exported(row):
    """The same rule as in tools/build-cn-catalog.py: an export version is not sold on the home market."""
    return cn.abroad({"market": row.get("Рынок") or "", "name": row.get("Версия") or ""})


def chosen(market, tables):
    """The first wave and every model of the market's top-30, best-selling first."""
    top = {}
    for r in tables[market]:
        rank = number(r.get(RANK[market]))
        if rank and rank <= TOP:
            top[(r["Марка"], r["Модель"])] = rank
    have = {(make, model) for make, model, _ in FIRST[market]}
    return FIRST[market] + [(make, model, []) for (make, model), _ in sorted(top.items(), key=lambda kv: (kv[1], kv[0]))
                            if (make, model) not in have]


def build(market, models, tables):
    main = tables["korea" if market == "korea" else "china"]
    imports = tables.get("korea_import", []) if market == "korea" else []
    makes = collections.OrderedDict()
    for make, model, aliases in models:
        rows = [r for r in main if r["Марка"] == make and r["Модель"] == model]
        rows = rows or [r for r in imports if r["Марка"] == make and r["Модель"] == model]
        if market == "china":
            rows = [hybrid_power(r) for r in rows if not exported(r)]
        if not rows:
            sys.exit(f"нет строк: {make} {model}")
        parts = [(model, rows, aliases)]
        if (make, model) in SPLIT:
            mark, other, other_native = SPLIT[(make, model)]
            old = [r for r in rows if mark in r.get("Название (родное)", "")]
            new = [r for r in rows if mark not in r.get("Название (родное)", "")]
            parts = [(model, new, aliases)]
            if old:
                parts.append((other, [dict(r, **{"Название (родное)": other_native}) for r in old], []))
        for name, its_rows, its_aliases in parts:
            makes.setdefault(make, collections.OrderedDict())[name] = model_spec(name, its_rows, its_aliases)

    files = {}
    index = {"generatedAt": DATE, "source": "data/model-engines-*.csv, tools/build-market-catalog.py", "makes": {}}
    for make, specs in sorted(makes.items()):
        file = make.lower().replace(" ", "-")
        files[f"{file}.json"] = {"make": make, "native": MAKE_NATIVE.get(make, ""), "models": dict(sorted(specs.items()))}
        index["makes"][make] = {"file": file, "native": MAKE_NATIVE.get(make, ""), "models": sorted(specs)}
    files["index.json"] = index
    return files


def dump(value):
    """One version, trim or body per line: the diff of a rebuild stays readable."""
    text = json.dumps(value, ensure_ascii=False, indent=1)
    return re.sub(r"\[[^\[\]{}]*\]", lambda m: re.sub(r"\s*\n\s*", " ", m.group()), text) + "\n"


def load_tables():
    return {"korea": read("model-engines-kr.csv"), "korea_import": import_rows(read("model-engines-kr-import.csv")),
            "china": read("model-engines-cn.csv")}


def main(out=OUT):
    tables = load_tables()
    for market in FIRST:
        models = chosen(market, tables)
        folder = os.path.join(out, market)
        os.makedirs(folder, exist_ok=True)
        for name, value in build(market, models, tables).items():
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(dump(value))
        print(market, len(models), "моделей")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else OUT)
