#!/usr/bin/env python3
"""Popularity of models in China — the ranking of the Chinese catalog (B61-ASIA, docs/MODEL-ASIA.md, 2026-12-08).

The official source, the China Passenger Car Association (CPCA, cpcaauto.com / data.cpcaauto.com), blocks automatic
reading (a «阻断页面» block page). Its retail figures are republished by CarNewsChina (carnewschina.com, robots.txt allows
articles) as yearly and monthly top lists by body type. This takes those tables: a press copy of CPCA retail figures,
an estimate of popularity, not an official file. Kept: year or month, body type, rank, model name, units, the URL.

    python3 tools/cn_sales_import.py -> data/cn-sales.json
"""
import hashlib
import html
import json
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.expanduser("~/.cache/autogood/registries/cn-sales")
OUT = os.path.join(ROOT, "data", "cn-sales.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128 Safari/537.36"
ARTICLES = [
    ("2024", "https://carnewschina.com/2025/01/20/2024-best-selling-sedan-suv-and-mpv-ranking-in-china/"),
    ("2025", "https://carnewschina.com/2026/01/19/2025-best-selling-suv-ranking-in-china-no-byd-model-in-top-5-tesla-model-y-took-lead/"),
    ("2025-11", "https://carnewschina.com/2025/12/15/best-selling-sedan-hatchback-suv-mpv-in-china-wuling-hongguang-mini-ev-tesla-model-y-wey-gaoshan-november-2025/"),
]


def fetch(url):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, hashlib.md5((url + "\n").encode()).hexdigest()[:10] + ".html")
    if not (os.path.exists(path) and os.path.getsize(path) > 10000):
        time.sleep(3)
        subprocess.run(["curl", "-s", "-L", "--max-time", "60", "-A", UA, "-o", path, url])
    return open(path, encoding="utf8", errors="replace").read()


def cell(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def main():
    rows = []
    for period, url in ARTICLES:
        page = fetch(url)
        for table in re.findall(r"<table.*?</table>", page, re.S):
            lines = [[cell(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)] for tr in re.findall(r"<tr.*?</tr>", table, re.S)]
            if not lines or len(lines[0]) < 3:
                continue
            body = re.sub(r"\s*model$", "", lines[0][1].strip().lower())
            for line in lines[1:]:
                if len(line) >= 3 and line[0].isdigit() and re.sub(r"\D", "", line[2]):
                    rows.append({"period": period, "body": body, "rank": int(line[0]), "model": line[1],
                                 "units": int(re.sub(r"\D", "", line[2])), "source": url})
    json.dump({"note": "CPCA retail figures as republished by CarNewsChina (press copy; CPCA site blocks automatic "
                       "reading) — popularity estimate", "rows": rows}, open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(f"{len(rows)} rows -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
