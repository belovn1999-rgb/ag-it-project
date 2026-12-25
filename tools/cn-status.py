#!/usr/bin/env python3
"""Status of the Chinese catalog (B61-ASIA, docs/MODEL-ASIA.md §5, 2026-12-25) — the same measure as Korea's
tools/kr-status.py: the share of versions whose field is confirmed by two independent sources, for the top-30 models
of China by sales (CPCA estimate, data/cn-sales.json) in generations on sale since 2015, and for the whole catalog.

    python3 tools/cn-status.py           -> table by make + top-30 line + goal line
    python3 tools/cn-status.py --gaps    -> top-30 generations on sale since 2015: versions, manufacturer tables, gaps

Owner 25.12 («Новая мера»): versions known only from a maker's table (no second independent source can exist for
them) stay in the catalog but are not counted in the percentage; goal — engine >= 90 %, gearbox and drive up to the
ceiling: 100 % minus the unconfirmed versions of makers whose tables will not come (CLOSED: site terms, 403, bot wall).
"""
import collections
import csv
import glob
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("krs", os.path.join(ROOT, "tools", "kr-status.py"))
krs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(krs)

CSV = os.path.join(ROOT, "data", "model-engines-cn.csv")
TABLES = os.path.expanduser("~/.cache/autogood/vin-china/china-cn")
FIELDS = ["мотор", "мощность", "коробка", "привод"]
GOAL_FIELDS = ["мотор", "коробка", "привод"]
# Makers whose tables will not come (owner 25.12; docs/MODEL-ASIA.md §5): FAW-Volkswagen (terms), FAW Toyota (403),
# Dongfeng Honda (bot wall) — by the models they build for China in the top-30.
CLOSED = {("Volkswagen", "Sagitar"), ("Volkswagen", "Magotan"), ("Volkswagen", "Tayron"), ("Toyota", "RAV4"),
          ("Toyota", "Corolla Cross"), ("Honda", "CR-V")}


def table_only(row):
    return (row.get("Примечание") or "").startswith("Только в таблице производителя")


def ceiling(rows, field):
    rows = [r for r in rows if counts(r, field)]
    bad = sum((r["Марка"], r["Модель"]) in CLOSED and not krs.ok(r, field) for r in rows)
    return round(100 * (len(rows) - bad) / len(rows)) if rows else 0


def rank(row):
    first = (row.get("Место по продажам в Китае (оценка)") or "").split()
    return int(first[0]) if first and first[0].isdigit() else None


def counts(row, field):
    """Owner 25.12: the gearbox of an electric car (one speed) is not counted in the China measure."""
    return not (field == "коробка" and row.get("Электрификация") == "EV")


def share(rows, field):
    rows = [r for r in rows if counts(r, field)]
    return round(100 * sum(krs.ok(r, field) for r in rows) / len(rows)) if rows else 0


def main():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig"), delimiter=";"))
    top_all = [r for r in rows if rank(r) and rank(r) <= 30 and krs.on_sale_since(r)]
    top = [r for r in top_all if not table_only(r)]
    by_make = collections.defaultdict(list)
    for r in rows:
        by_make[r["Марка"]].append(r)
    print("| Марка | Версий | " + " | ".join(FIELDS) + " |")
    print("|---|---|" + "---|" * len(FIELDS))
    for make, rs in sorted(by_make.items(), key=lambda kv: -len(kv[1])):
        print(f"| {make} | {len(rs)} | " + " | ".join(str(share(rs, f)) for f in FIELDS) + " |")
    print(f"| все | {len(rows)} | " + " | ".join(f"**{share(rows, f)}**" for f in FIELDS) + " |")
    print()
    print(f"топ-30 Китая, поколения в продаже с 2015: {len(top)} версий без {len(top_all) - len(top)} «только в таблице» "
          f"(коробка — без электромобилей, {sum(counts(r, 'коробка') for r in top)}), %: "
          + ", ".join(f"{f} {share(top, f)}" for f in FIELDS))
    goal = {"мотор": 90, "коробка": ceiling(top, "коробка"), "привод": ceiling(top, "привод")}
    low = [f"{f} {share(top, f)} из {goal[f]}" for f in GOAL_FIELDS if share(top, f) < goal[f]]
    print("цель (топ-30 с 2015: мотор >= 90 %, коробка и привод до потолка "
          f"{goal['коробка']} и {goal['привод']} %): "
          + ("выполнена" if not low else "не выполнена — ниже: " + ", ".join(low)))
    if "--gaps" in sys.argv:
        tables = collections.Counter()
        for f in glob.glob(os.path.join(TABLES, "*", "*.json")):
            tables[tuple(json.load(open(f, encoding="utf8"))["key"].split("|", 2))] += 1
        gens = collections.defaultdict(list)
        for r in top:
            gens[(r["Марка"], r["Модель"], r["Поколение"])].append(r)
        print()
        for key, rs in sorted(gens.items(), key=lambda kv: rank(kv[1][0])):
            gaps = {f: sum(counts(r, f) and not krs.ok(r, f) for r in rs) for f in GOAL_FIELDS}
            print(f"{rank(rs[0]):>2} {' | '.join(key)[:80]:80} версий {len(rs):>2}, таблиц {tables.get(key, 0)}; "
                  "не подтверждено: " + ", ".join(f"{f} {n}" for f, n in gaps.items()))
    sys.exit(0 if not low else 1)


if __name__ == "__main__":
    main()
