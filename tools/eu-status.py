#!/usr/bin/env python3
"""Status of the Europe catalogue (B61): share of versions confirmed by two sources, as in docs/MODEL-STATUS.md.

    python3 tools/eu-status.py                 # 33 main brands, versions on sale since 2010, EU market
    python3 tools/eu-status.py --brands        # also the table by brand
    python3 tools/eu-status.py --gaps привод   # generations with the most unconfirmed versions for one field

Reads data/model-engines.csv. «Confirmed» = «подтверждено…» or «ручная проверка…» (manual check counts, as on 08.12).
Main brands = the first 33 rows of the brand table in docs/MODEL-STATUS.md. Goal of the plan (owner 07.12): >= 90 %.
Trims (комплектации) are counted elsewhere (model-trims), not here.
"""
import csv
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "data", "model-engines.csv")
STATUS = os.path.join(ROOT, "docs", "MODEL-STATUS.md")
FIELDS = {"мотор": "мотор", "годы поколения": "годы", "рестайлинг": "фаза", "коробка": "коробка", "привод": "привод",
          "годы мотора": "годы версии"}
GOAL = 90
SKIP = {"Марка", "33 основные марки", "остальные 36 марок", "все марки"}


def main_brands():
    names = []
    for line in open(STATUS, encoding="utf-8"):
        if line.startswith("| ") and not line.startswith("|---"):
            name = line.split("|")[1].strip()
            if name not in SKIP:
                names.append(name)
    return names[:33]


def last_year(row):
    years = row["Годы (проверено)"] or row["Годы (источник)"]
    if "н. в." in years:
        return 9999
    found = [int(y) for y in re.findall(r"(?:19|20)\d\d", years)]
    return max(found) if found else 0


def ok(row, field):
    return row["Подтверждение: " + field].startswith(("подтверждено", "ручная проверка"))


def shares(rows):
    out = {name: round(100 * sum(ok(r, f) for r in rows) / len(rows)) for name, f in FIELDS.items()}
    out["места (заполнено)"] = round(100 * sum(bool(r["Места"]) for r in rows) / len(rows))
    return out


def main():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig"), delimiter=";"))
    brands = main_brands()
    sel = [r for r in rows if r["Марка"] in brands and not r["Рынок"] and last_year(r) >= 2010]
    total = shares(sel)
    print(f"33 основные марки, версии с 2010, рынок ЕС: {len(sel)} версий, %: " + ", ".join(f"{k} {v}" for k, v in total.items()))
    low = [k for k in FIELDS if total[k] < GOAL]
    print(f"цель >= {GOAL} %: " + ("выполнена" if not low else "не выполнена — ниже: " + ", ".join(f"{k} {total[k]}" for k in low)))
    if "--brands" in sys.argv:
        by = defaultdict(list)
        for r in sel:
            by[r["Марка"]].append(r)
        print("\n| Марка | Версий | " + " | ".join(total) + " |")
        print("|---|---|" + "---|" * len(total))
        for brand in brands:
            if by[brand]:
                print(f"| {brand} | {len(by[brand])} | " + " | ".join(str(v) for v in shares(by[brand]).values()) + " |")
    if "--gaps" in sys.argv:
        name = sys.argv[sys.argv.index("--gaps") + 1]
        field = FIELDS[name]
        gaps, why = Counter(), defaultdict(Counter)
        for r in sel:
            if not ok(r, field):
                key = (r["Марка"], r["Модель"], r["Поколение"])
                gaps[key] += 1
                why[key][r["Подтверждение: " + field].split(":")[0][:30]] += 1
        print(f"\n{name}: не подтверждено {sum(gaps.values())} версий; поколения с наибольшим числом:")
        for key, n in gaps.most_common(40):
            print(f"  {n:4} {' | '.join(key)}  ({', '.join(f'{k} {v}' for k, v in why[key].most_common(2))})")
    sys.exit(0 if not low else 1)


if __name__ == "__main__":
    main()
