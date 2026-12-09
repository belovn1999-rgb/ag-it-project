#!/usr/bin/env python3
"""New-car registrations in Seoul — a voice of the Korean catalog for years of sale and popularity (B61-ASIA, 2026-12-09).

Seoul Metropolitan Government, «서울특별시_신규 자동차 등록 정보» (data.seoul.go.kr OA-22359, listed on data.go.kr as
15146162 / 15113438; licence «공공저작물 출처표시 제1유형» — free use with the source named; the portal's robots.txt
allows all). Every new car registered in Seoul, 2015–2021: first-registration date, district, model name (차명),
maker, size class, fuel, the type-approval spec number (제원관리번호).

Kept, aggregated only (no single car, no district): per maker + model name + fuel + size class — the first and the
last month of registration, the number of cars, the distinct spec numbers. The model name is the registration name
(«쏘나타», «그랜저 IG», «BMW 520d»), not a generation; the catalog matches it to generations by years.

    python3 tools/kr_seoul_import.py -> data/kr-seoul-registrations.json
"""
import collections
import datetime
import json
import os
import re
import zipfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.expanduser("~/.cache/autogood/registries/kr-seoul/seoul-new-cars.xlsx")
OUT = os.path.join(ROOT, "data", "kr-seoul-registrations.json")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def shared(z):
    out = []
    with z.open("xl/sharedStrings.xml") as f:
        for _, el in ET.iterparse(f):
            if el.tag == NS + "si":
                out.append("".join(t.text or "" for t in el.iter(NS + "t")))
                el.clear()
    return out


def rows(z, sheet, strings):
    with z.open(sheet) as f:
        for _, el in ET.iterparse(f):
            if el.tag != NS + "row":
                continue
            cells = {}
            for c in el.findall(NS + "c"):
                col = re.match(r"[A-Z]+", c.get("r")).group(0)
                v = c.find(NS + "v")
                if v is None:
                    inline = c.find(NS + "is")
                    cells[col] = "".join(t.text or "" for t in inline.iter(NS + "t")) if inline is not None else ""
                else:
                    cells[col] = strings[int(v.text)] if c.get("t") == "s" else v.text
            el.clear()
            yield [cells.get(k, "") for k in "ABCDEFG"]


def month(value):
    value = str(value or "").strip()
    m = re.match(r"((?:19|20)\d\d)[-./]?(\d\d)", value)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    if re.fullmatch(r"\d{5}(\.\d+)?", value):  # an Excel date number
        d = datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(value)))
        return f"{d.year}-{d.month:02d}"
    return ""


def main():
    z = zipfile.ZipFile(FILE)
    strings = shared(z)
    agg = {}
    header = None
    sheets = sorted(n for n in z.namelist() if n.startswith("xl/worksheets/sheet"))
    for sheet in sheets:
        for i, row in enumerate(rows(z, sheet, strings)):
            if i == 0:
                header = row
                continue
            # 최초등록일, 사용본거지, 차명, 제작업체, 규모, 연료, 제원관리번호 — the district is not kept.
            date, _district, name, maker, size, fuel, spec = row
            m = month(date)
            if not name or not m:
                continue
            k = (maker.strip(), name.strip(), fuel.strip(), size.strip())
            a = agg.setdefault(k, {"first": m, "last": m, "cars": 0, "specs": set()})
            a["first"], a["last"] = min(a["first"], m), max(a["last"], m)
            a["cars"] += 1
            if spec:
                a["specs"].add(spec.strip())
    out = [{"maker": k[0], "name": k[1], "fuel": k[2], "size": k[3], "first": a["first"], "last": a["last"],
            "cars": a["cars"], "specs": sorted(a["specs"])[:50], "spec_count": len(a["specs"])}
           for k, a in sorted(agg.items(), key=lambda kv: -kv[1]["cars"])]
    json.dump({"source": "data.seoul.go.kr OA-22359 «서울특별시_신규 자동차 등록 정보» (공공저작물 출처표시 제1유형), "
                         "aggregated by maker, model name, fuel, size class; columns: " + " / ".join(header or []),
               "rows": out}, open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print(len(out), "model names,", sum(r["cars"] for r in out), "cars ->", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
