#!/usr/bin/env python3
"""Status of the Korea catalogue: share of engine versions confirmed by two sources, per brand and field.

    python3 tools/kr-status.py            # table by brand
    python3 tools/kr-status.py --gaps     # also: generations with the most unconfirmed versions (what to ask VIN Check)

Reads data/model-engines-kr.csv (built by tools/build-kr-catalog.py). The goal of B61-ASIA (MODEL-ASIA.md §5):
every field >= 90 % confirmed. Exit code 0 when the goal is met for all fields, 1 otherwise.
"""
import csv
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "data", "model-engines-kr.csv")
FIELDS = ["мотор", "мощность", "коробка", "привод", "фазы", "годы мотора", "места", "комплектации"]
GOAL = 90


def ok(row, field):
    return row.get("Подтверждение: " + field, "").startswith("подтверждено")


def main():
    with open(CSV, encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle, delimiter=";"))
    brands = defaultdict(list)
    for r in rows:
        brands[r["Марка"]].append(r)
    print("| Марка | Версий | " + " | ".join(FIELDS) + " |")
    print("|---|---|" + "---|" * len(FIELDS))
    for brand, sel in sorted(brands.items(), key=lambda kv: -len(kv[1])):
        print(f"| {brand} | {len(sel)} | " + " | ".join(str(round(100 * sum(ok(r, f) for r in sel) / len(sel))) for f in FIELDS) + " |")
    total = {f: round(100 * sum(ok(r, f) for r in rows) / len(rows)) for f in FIELDS}
    print(f"| все | {len(rows)} | " + " | ".join(f"**{total[f]}**" for f in FIELDS) + " |")
    low = [f for f in FIELDS if total[f] < GOAL]
    print(f"\nцель {GOAL} %: " + ("выполнена" if not low else "не выполнена — ниже: " + ", ".join(f"{f} {total[f]}" for f in low)))
    if "--gaps" in sys.argv:
        gaps = Counter()
        for r in rows:
            missing = sum(not ok(r, f) for f in FIELDS)
            gaps[(r["Марка"], r["Модель"], r["Поколение"], r["Годы"])] += missing
        print("\nпоколения с наибольшим числом неподтверждённых полей (версия × поле):")
        for (brand, model, gen, years), n in gaps.most_common(60):
            print(f"  {n:4d}  {brand} | {model} | {gen} | {years}")
    return 0 if not low else 1


if __name__ == "__main__":
    sys.exit(main())
