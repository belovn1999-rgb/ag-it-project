#!/usr/bin/env python3
"""Official domestic (South Korea) sales by model and year — the popularity ranking of the Korean catalog
(B61-ASIA, docs/MODEL-ASIA.md, 2026-12-08). The data.go.kr registration register needs a key; the makers publish their
own sales for investors, openly (robots.txt allows):

  - Hyundai (with Genesis): hyundai.com IR «Sales Results», yearly «sales by model» xlsx, 2016–2026; the list of files
    comes from POST /wsvc/ww/salesPerformance.list.do (lang=en&year=YYYY). Block «Domestic», models with their
    generation code («Avante (CN7 HEV)»), columns Jan…Dec, Total.
  - Kia: worldwide.kia.com IR «Monthly Sales Results», «YYYY Sales by Model» xls / xlsx, 2009–2026; the list from
    /api/investors/business-sales-results. Block «Domestic».
  - KG Mobility: kg-mobility.com IR «판매실적», one xlsx a year 2010–2026 (a sheet per year), block «Domestic» / «내수».

Kept: brand, the model name as the file writes it, year, domestic units. Nothing else. Files cached in
~/.cache/autogood/registries/kr-sales; one request every 3 s.

    uv run --with openpyxl --with xlrd python3 tools/kr_sales_import.py -> data/kr-sales.json
"""
import json
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.expanduser("~/.cache/autogood/registries/kr-sales")
OUT = os.path.join(ROOT, "data", "kr-sales.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128 Safari/537.36"
_last = [0.0]


def get(url, path=None, data=None):
    wait = 3 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    cmd = ["curl", "-s", "-L", "--max-time", "120", "-A", UA]
    if data:
        cmd += ["-X", "POST", "-d", data]
    if path:
        cmd += ["-o", path]
    out = subprocess.run(cmd + [url], capture_output=True).stdout
    _last[0] = time.time()
    return out


def fetch(url, name):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not (os.path.exists(path) and os.path.getsize(path) > 1000):
        get(url, path)
    return path


def rows_of(path):
    """Every sheet as (sheet name, list of row value lists)."""
    if open(path, "rb").read(4) == b"\xd0\xcf\x11\xe0":  # the old Excel format, whatever the name says
        import xlrd
        book = xlrd.open_workbook(path)
        return [(s.name, [s.row_values(i) for i in range(s.nrows)]) for s in book.sheets()]
    import openpyxl
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    return [(s.title, [list(r) for r in s.iter_rows(values_only=True)]) for s in book.worksheets]


def number(value):
    if isinstance(value, (int, float)):
        return int(value)
    text = re.sub(r"[^\d]", "", str(value or ""))
    return int(text) if text else None


def _total_column(rows):
    for row in rows:
        for i, c in enumerate(row):
            if isinstance(c, str) and re.fullmatch(r"(total|합계|계|누계)", c.strip().lower()):
                return i, row
    return None, None


def _months(row, head):
    """The 12 month cells of a row (by the header «Jan»…«Dec» / «1월»…)."""
    idx = [i for i, h in enumerate(head or []) if isinstance(h, str) and re.match(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d{1,2}월)", h.strip().lower())]
    return [number(row[i]) or 0 for i in idx if i < len(row)]


def domestic(rows, layout):
    """{model: domestic units} and the file's own domestic total (to check the sum).

    hyundai — after the row «Domestic» until «Total»: model in column C, «Total» column of the header;
    kia     — the rows above the row whose column B is «Domestic» (that row is the domestic total);
    kgm     — after the row with «Domestic» in column A until «Domestic Total»: model in column C, total = sum of months.
    """
    out, check = {}, None
    if layout == "kia":
        col, head = _total_column(rows)
        for row in rows:
            label = str(row[1]).strip() if len(row) > 1 and row[1] else ""
            if label.lower() == "domestic":
                check = number(row[col]) if col is not None else None
                break
            name = next((str(c).strip() for c in row[2:5] if isinstance(c, str) and c.strip()), "")
            if name and col is not None and col < len(row) and row[col] is None:
                # A «Total» cell left as a formula without its value (Kia 2021, EV6): the months.
                row = list(row)
                row[col] = sum(number(c) or 0 for c in row[col + 1:col + 13])
            # «Ordinary Vehicle» / «Special Vehicle» (2023+) are subtotals of the rows above them.
            if name and col is not None and col < len(row) and number(row[col]) is not None and name.lower() != "total" \
                    and not re.search(r"vehicle$", name.lower()):
                out[name] = out.get(name, 0) + number(row[col])
        return out, check
    inside, head = False, None
    col, top = _total_column(rows)
    for row in rows:
        cells = list(row)
        first = str(cells[0]).strip().lower() if cells and cells[0] else ""
        second = str(cells[1]).strip().lower() if len(cells) > 1 and cells[1] else ""
        if not inside and ("domestic" in (first, second) or first.startswith("domestic") and "total" not in first):
            inside, head = True, (cells if any(isinstance(c, str) and c.strip().lower().startswith("jan") for c in cells) else top)
            continue
        if not inside:
            continue
        if re.match(r"(domestic total|total)$", second) or re.match(r"total$", first) or first == "export":
            if layout == "kgm" and second.startswith("domestic total"):
                check = sum(_months(cells, head))
            elif layout == "hyundai" and col is not None and col < len(cells):
                check = number(cells[col])
            break
        name = str(cells[2]).strip() if len(cells) > 2 and cells[2] else ""
        if not name or re.match(r"(sub[- ]?total|total)", name.lower()):
            continue
        if layout == "hyundai" and col is not None and col < len(cells):
            units = number(cells[col]) or 0
        else:
            units = sum(_months(cells, head))
        out[name] = out.get(name, 0) + units
    return out, check


def hyundai():
    for year in range(2015, 2026):
        reply = get("https://www.hyundai.com/wsvc/ww/salesPerformance.list.do", data=f"lang=en&year={year}")
        try:
            items = json.loads(reply)["data"]["list"]
        except (ValueError, KeyError, TypeError):
            items = []
        paths = [i.get("attrSalesModelValue") for i in items if i.get("attrSalesModelValue")]
        if not paths:
            print(f"Hyundai {year}: файла нет", flush=True)
            continue
        url = "https://www.hyundai.com" + paths[0]
        path = fetch(url, f"hyundai-{year}.xlsx")
        sheets = rows_of(path)
        yield "Hyundai", year, *domestic(sheets[0][1], "hyundai"), url


def kia():
    # «year=0» lists 2021 and older only; a year of its own lists the newer ones.
    found = {}
    for year in range(2015, 2026):
        for page in (1, 2, 3):
            reply = get(f"https://worldwide.kia.com/api/investors/business-sales-results?year={year}&page={page}&language=en")
            try:
                items = json.loads(reply)["data"]["list"]
            except (ValueError, KeyError, TypeError):
                break
            for item in items:
                for f in item.get("files", []):
                    m = re.match(r"(20\d\d) Sales by Model", f.get("title", ""))
                    if m and int(m.group(1)) == year:
                        found.setdefault(year, f["path"])
            if year in found or len(items) < 5:
                break
    for year, p in sorted(found.items()):
        ext = ".xls" if p.endswith(".xls") else ".xlsx"
        url = "https://worldwide.kia.com/files/" + p
        path = fetch(url, f"kia-{year}{ext}")
        sheets = rows_of(path)
        yield "Kia", year, *domestic(sheets[0][1], "kia"), url


def kgm():
    reply = get("https://web.kg-mobility.com/app/display/about/getAboutKGMDataRoomContentsList.do")
    items = json.loads(reply)["body"]["salesList"]
    for item in items:
        m = re.match(r"(20\d\d)", item["fileNm"])
        if not m or not 2015 <= int(m.group(1)) <= 2025:
            continue
        year = int(m.group(1))
        path = fetch(item["fileUrl"], f"kgm-{year}.xlsx")
        sheets = rows_of(path)
        sheet = next((rows for name, rows in sheets if str(year) in name), sheets[0][1] if len(sheets) == 1 else sheets[1][1])
        yield "KG Mobility", year, *domestic(sheet, "kgm"), item["fileUrl"]


def main():
    out = []
    for source in (hyundai, kia, kgm):
        for brand, year, models, check, url in source():
            total = sum(models.values())
            print(f"{brand} {year}: {len(models)} моделей, сумма {total}, итог файла {check}", flush=True)
            out.append({"brand": brand, "year": year, "domestic": models, "file_total": check, "source": url})
    json.dump({"note": "официальные продажи на внутреннем рынке Кореи по моделям (IR производителей)", "rows": out},
              open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(f"-> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
