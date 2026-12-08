#!/usr/bin/env python3
"""Merge the Wikipedia collection of the Chinese catalog (B61-ASIA, 2026-12-08) into data/model-cn-wiki.json.

The rows were read from Wikipedia (en, zh) by six collectors, one file per group of makers (scratchpad
cn-wiki-G1…G6.json). Here: model names without explanations in brackets («Passat (China, SAIC-VW)» -> «Passat»,
«Big Dog [Dargo]» -> «Big Dog»), and «miit_names» — the Chinese names the MIIT register is searched by (the native
name without «DM-i» / «EV» and explanations, split on «/»).

    python3 tools/cn_wiki_merge.py <folder with cn-wiki-G*.json>
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "model-cn-wiki.json")
MODEL = {"Big Dog [Dargo]": "Big Dog", "Passat (China, SAIC-VW)": "Passat", "Taos (China: Tharu 途岳)": "Tharu",
         "C-Class L (Beijing Benz)": "C-Class L", "GLC L (Beijing Benz)": "GLC L", "Electra Encasa (GL8 Encasa)": "GL8 Encasa"}
NATIVE = {("Toyota", "Corolla Cross"): "卡罗拉锐放"}
EXTRA = {("Changan", "CS75 Plus"): ["CS75"], ("Chery", "Tiggo 8"): ["瑞虎8"], ("Haval", "Big Dog"): ["哈弗大狗", "大狗"],
         ("Mercedes-Benz", "C-Class L"): ["奔驰C级", "C级"], ("Mercedes-Benz", "GLC L"): ["奔驰GLC", "GLC"],
         ("Audi", "A6L"): ["奥迪A6L"], ("Audi", "Q5L"): ["奥迪Q5L"], ("Honda", "CR-V"): ["CR-V"]}


def miit_names(native):
    out = []
    for part in re.split(r"\s*/\s*", re.sub(r"[(（][^)）]*[)）]", "", native or "")):
        part = re.sub(r"\s+(DM-i|DM-p|EV|PHEV|Plus II.*|第.代.*)$", "", part.strip(), flags=re.I).strip()
        if part and not re.fullmatch(r"[A-Za-z\s-]+", part) or part in ("CR-V",):
            out.append(part.replace(" ", ""))
    return out


def main():
    folder = sys.argv[1]
    rows = []
    for path in sorted(glob.glob(os.path.join(folder, "cn-wiki-G*.json"))):
        data = json.load(open(path, encoding="utf8"))
        rows += data["rows"] if isinstance(data, dict) else data
    for row in rows:
        row["model"] = MODEL.get(row["model"], row["model"])
        row["native_name"] = row.get("native_name") or NATIVE.get((row["brand"], row["model"]), "")
        names = miit_names(row["native_name"]) + EXTRA.get((row["brand"], row["model"]), [])
        row["miit_names"] = list(dict.fromkeys(names))
    json.dump({"source": "Wikipedia (en, zh), collected 2026-12-08 (MediaWiki API; index.php?action=raw where rate-limited)",
               "rows": rows}, open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(f"{len(rows)} generations, {sum(len(r.get('engines') or []) for r in rows)} engines -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
