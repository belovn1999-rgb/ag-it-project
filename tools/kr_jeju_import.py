#!/usr/bin/env python3
"""Cars registered in Jeju — a voice of the Korean catalog for displacement and engine years (B61-ASIA, 2026-12-09).

Jeju Special Self-Governing Province, «제주특별자치도_자동차등록대수현황» (data.go.kr 15128848, licence «이용허락범위 제한
없음» — no restriction; state 2024-05-31, 706 538 cars registered since 1956): car name (차명), model year (모델연도),
displacement (배기량, cm³), fuel, use, size class, type, first registration date.

Kept, aggregated only (no single car): per car name + fuel + displacement — the first and the last model year, the first
and the last month of first registration, the number of cars. Jeju is a rental island: rental fleets (영업용) bring
nearly every Korean model of every year.

    python3 tools/kr_jeju_import.py -> data/kr-jeju-registrations.json
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.expanduser("~/.cache/autogood/registries/kr-jeju/jeju-all.csv")
OUT = os.path.join(ROOT, "data", "kr-jeju-registrations.json")


def main():
    agg = {}
    with open(FILE, encoding="cp949", errors="replace", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("차종종별") not in ("승용", "승합"):
                continue
            name = (row.get("차명") or "").strip()
            try:
                my, cc = int(row["모델연도"]), int(row["배기량"] or 0)
            except ValueError:
                continue
            if not name or my < 1990:
                continue
            reg = (row.get("최초등록일") or "")[:7]
            k = (name, row.get("연료", "").strip(), cc, row.get("차종종별"))
            a = agg.setdefault(k, {"my": [my, my], "reg": [reg, reg], "cars": 0, "rental": 0, "years": {}})
            a["years"][my] = a["years"].get(my, 0) + 1
            a["my"] = [min(a["my"][0], my), max(a["my"][1], my)]
            if reg:
                a["reg"] = [min(a["reg"][0] or reg, reg), max(a["reg"][1], reg)]
            a["cars"] += 1
            a["rental"] += row.get("용도구분") == "영업용"
    rows = [{"name": k[0], "fuel": k[1], "cc": k[2], "kind": k[3], "my_from": a["my"][0], "my_to": a["my"][1],
             "reg_from": a["reg"][0], "reg_to": a["reg"][1], "cars": a["cars"], "rental": a["rental"],
             "years": {str(y): n for y, n in sorted(a["years"].items())}}
            for k, a in sorted(agg.items(), key=lambda kv: -kv[1]["cars"]) if a["cars"] >= 3]
    json.dump({"source": "data.go.kr 15128848 «제주특별자치도_자동차등록대수현황» (이용허락범위 제한 없음), state 2024-05-31; "
                         "passenger cars and vans, model year ≥ 1990, aggregated by name, fuel, displacement; ≥ 3 cars",
               "rows": rows}, open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print(len(rows), "names x fuel x cc,", sum(r["cars"] for r in rows), "cars ->", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
