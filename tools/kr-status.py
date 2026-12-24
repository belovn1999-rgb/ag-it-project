#!/usr/bin/env python3
"""Status of the Korea catalogue: share of engine versions confirmed by two sources, per brand and field.

    python3 tools/kr-status.py            # table by brand
    python3 tools/kr-status.py --gaps     # also: generations with the most unconfirmed versions (what to ask VIN Check)

Reads data/model-engines-kr.csv (built by tools/build-kr-catalog.py). The goal of B61-ASIA (MODEL-ASIA.md §5):
engine, gearbox, drive >= 90 % for generations on sale since 2015 (owner 24.12).
    --gaps lists generations by missing goal fields; --gaps --all — by all fields of all generations. Exit code 0 when the goal is met for all fields, 1 otherwise.
"""
import csv
import re
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "data", "model-engines-kr.csv")
FIELDS = ["мотор", "мощность", "коробка", "привод", "фазы", "годы мотора", "места", "комплектации"]
GOAL = 90
# Owner 24.12: the goal is engine, gearbox and drive >= 90 % for generations on sale since 2015; other fields — as much
# as open sources give.
GOAL_FIELDS = ["мотор", "коробка", "привод"]
GOAL_FROM = 2015


def on_sale_since(row, year=GOAL_FROM):
    years = [int(y) for y in re.findall(r"(?:19|20)\d\d", row.get("Годы", "").split("(")[0])]
    open_end = bool(re.search(r"–\s*$|–\s*\(", row.get("Годы", ""))) or row.get("Годы", "").rstrip().endswith("–")
    return bool(years) and (open_end or max(years) >= year)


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
    sel = [r for r in rows if on_sale_since(r)]
    share = {f: round(100 * sum(ok(r, f) for r in sel) / len(sel)) for f in FIELDS}
    print(f"\nпоколения в продаже с {GOAL_FROM}: {len(sel)} версий, %: " + ", ".join(f"{f} {share[f]}" for f in FIELDS))
    low = [f for f in GOAL_FIELDS if share[f] < GOAL]
    print(f"цель (с {GOAL_FROM}: " + ", ".join(GOAL_FIELDS) + f" >= {GOAL} %): " + ("выполнена" if not low else "не выполнена — ниже: " + ", ".join(f"{f} {share[f]}" for f in low)))
    if "--gaps" in sys.argv:
        gaps = Counter()
        for r in (rows if "--all" in sys.argv else [r for r in rows if on_sale_since(r)]):
            missing = sum(not ok(r, f) for f in (FIELDS if "--all" in sys.argv else GOAL_FIELDS))
            gaps[(r["Марка"], r["Модель"], r["Поколение"], r["Годы"])] += missing
        print("\nпоколения с наибольшим числом неподтверждённых полей (версия × поле):")
        for (brand, model, gen, years), n in gaps.most_common(60):
            print(f"  {n:4d}  {brand} | {model} | {gen} | {years}")
    return 0 if not low else 1


if __name__ == "__main__":
    sys.exit(main())
