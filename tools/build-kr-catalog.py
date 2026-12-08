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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI = os.path.join(ROOT, "data", "model-kr-wiki.json")
OUT = os.path.join(ROOT, "data", "model-engines-kr.csv")

FUEL = {"gasoline": "бензин", "diesel": "дизель", "lpg": "газ (LPG)", "hybrid": "гибрид", "plug-in hybrid": "plug-in гибрид",
        "electric": "электро", "hydrogen fuel cell": "водород", "lpg hybrid": "гибрид (LPG)"}
ELECTRIC = {"hybrid": "HEV", "plug-in hybrid": "PHEV", "electric": "EV", "hydrogen fuel cell": "FCEV"}
COLUMNS = ["Марка", "Модель", "Название (родное)", "Поколение", "Годы", "Рестайлинг, год", "Кузов", "Версия", "Топливо",
           "Электрификация", "Объём, см³", "Мощность, л.с.", "Мощность, кВт", "Коробка", "Привод", "Рынок",
           "Линии (комплектации)", "Подтверждение: мотор", "Подтверждение: мощность", "Подтверждение: коробка",
           "Подтверждение: привод", "Второй источник", "Примечание", "Источник"]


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
    if re.search(r"자동\s*(\d)", text):
        out.add(re.search(r"자동\s*(\d)", text).group(1) + "AT")
    if re.search(r"(\d)\s*자동", text):
        out.add(re.search(r"(\d)\s*자동", text).group(1) + "AT")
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


def load_lists(folder):
    lists = collections.defaultdict(list)
    for path in glob.glob(os.path.join(folder, "*", "*.json")):
        item = json.load(open(path, encoding="utf8"))
        if item.get("key"):
            brand, model, gen = (item["key"].split("|") + ["", ""])[:3]
            lists[(brand, model.lower(), gen.upper())].append(item)
    return lists


def match(engine, listed):
    """The price list's engine of the same fuel family and displacement. Several engines of one size (Morning 1.0 MPI
    76 PS and 1.0 T-GDi 100 PS): the closest power; more than 10 % apart — not this engine (a version the current list
    no longer sells), no pair."""
    fam = fuel_family(engine.get("fuel"))
    cc = engine.get("cc")
    lt = litres(engine.get("name"))
    same = []
    for other in listed:
        if fuel_family(other.get("fuel")) != fam:
            continue
        their = other.get("cc")
        if (cc and their and abs(cc - their) <= 30) or (not cc and lt and their and abs(lt - their / 1000) <= 0.06):
            same.append(other)
    ps = engine.get("ps") or (round(engine["kw"] / 0.7355) if engine.get("kw") else None)
    powered = [(min(abs(ps - p) / p for p in (o.get("power_ps"), o.get("system_power_ps")) if p), o) for o in same
               if ps and (o.get("power_ps") or o.get("system_power_ps"))]
    if powered:
        gap, best = min(powered, key=lambda x: x[0])
        hybrid_ice = fam in ("hev", "phev") and not best.get("system_power_ps") and best.get("power_ps", 0) < ps
        return best if gap <= 0.10 or hybrid_ice else None
    return same[0] if same else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vin", default=os.path.expanduser("~/.cache/autogood/vin-korea/korea"))
    args = parser.parse_args()
    wiki = json.load(open(WIKI, encoding="utf8"))["rows"]
    lists = load_lists(args.vin)
    rows, counts = [], collections.Counter()
    for gen in wiki:
        listed_files = lists.get((gen["brand"], gen["model"].lower(), (gen.get("generation") or "").upper()), [])
        listed = [e for f in listed_files for e in f.get("engines", [])]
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
            for name, value in status.items():
                if value:
                    counts[(name, value.split(":")[0])] += 1
            rows.append({
                "Марка": gen["brand"], "Модель": gen["model"], "Название (родное)": gen.get("native_name", ""),
                "Поколение": gen.get("generation", ""), "Годы": gen.get("years", ""),
                "Рестайлинг, год": ", ".join(map(str, gen.get("facelifts") or [])), "Кузов": ", ".join(gen.get("bodies") or []),
                "Версия": engine.get("name", ""), "Топливо": FUEL.get((engine.get("fuel") or "").lower(), engine.get("fuel") or ""),
                "Электрификация": ELECTRIC.get((engine.get("fuel") or "").lower(), ""),
                "Объём, см³": engine.get("cc") or (other or {}).get("cc") or "", "Мощность, л.с.": ps or "", "Мощность, кВт": kw or "",
                "Коробка": engine.get("gearbox") or "", "Привод": engine.get("drive") or "", "Рынок": engine.get("market", ""),
                "Линии (комплектации)": "; ".join(gen.get("trims") or []),
                "Подтверждение: мотор": status["мотор"], "Подтверждение: мощность": status["мощность"] or "одна база: Википедия" if ps else "",
                "Подтверждение: коробка": status["коробка"] or ("одна база: Википедия" if engine.get("gearbox") else ""),
                "Подтверждение: привод": status["привод"] or ("одна база: Википедия" if engine.get("drive") else ""),
                "Второй источник": " ".join(f.get("source", "") for f in listed_files[:1]) if other else "",
                "Примечание": gen.get("notes", ""), "Источник": " ".join(gen.get("sources") or []),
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
    print(f"{len(wiki)} generations, {len(rows)} engines, price lists for {len(lists)} generations -> {os.path.relpath(OUT, ROOT)}")
    for key, n in sorted(counts.items()):
        print(" ", key, n)


if __name__ == "__main__":
    main()
