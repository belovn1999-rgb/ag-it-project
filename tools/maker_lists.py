#!/usr/bin/env python3
"""The engines of the makers' own lists (Korean price lists, Chinese spec tables) as facts only, for the market catalog.

    python3 tools/maker_lists.py     # local cache + data/kr-price-facts, data/cn-tables -> data/asia-maker-engines.json

{market: {key: [[year, [engine]]]}}; engine = [family, cc, powers л.с., boxes a/m, drives, system л.с. or null].
Korea's key is «brand|model lower|GENERATION», China's «brand|model|generation». Sites whose agreement forbids copying
are not taken into the file.
"""

import collections
import importlib.util
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "asia-maker-engines.json")
CLOSED = ("audi.cn", "faw-vw.com")


def _cn():
    spec = importlib.util.spec_from_file_location("cn_catalog", os.path.join(ROOT, "tools", "build-cn-catalog.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def korean(kr):
    out = collections.defaultdict(list)
    folder = os.path.expanduser("~/.cache/autogood/vin-korea/korea")
    for (brand, model, gen), items in kr.load_lists(folder).items():
        for item in items:
            year = re.search(r"(?:19|20)\d\d", str(item.get("valid") or "") + " " + str(item.get("model_year") or ""))
            engines = []
            for e in item.get("engines") or []:
                family = kr.fuel_family(e.get("fuel"))
                family = {"diesel": "diesel", "lpg": "lpg", "hev": "hev", "phev": "phev", "ev": "ev", "fcev": "fcev"}.get(family, "ice_p")
                boxes = sorted({"m" if b.endswith("MT") else "a" for b in kr.gearboxes(e.get("transmission_native"))})
                engines.append([family, e.get("cc") or 0,
                                [p for p in (e.get("power_ps"), e.get("system_power_ps")) if p], boxes,
                                sorted(kr.drives(" ".join(e.get("drives") or []))),
                                int(e["system_power_ps"]) if str(e.get("system_power_ps") or "").isdigit() else None])
            out[f"{brand}|{model}|{gen}"].append([int(year.group()) if year else None, engines])
    return out


def chinese(cn):
    out = collections.defaultdict(list)
    for (brand, model, gen), tables in cn.load_tables().items():
        for tab in tables:
            if any(site in (tab.get("source") or "") for site in CLOSED):
                continue
            year = re.search(r"(?:19|20)\d\d", str(tab.get("model_year") or "") + " " + str(tab.get("captured") or ""))
            engines = []
            for e in tab.get("engines") or []:
                family = {"PHEV": "phev", "EREV": "phev", "EV": "ev", "HEV": "hev"}.get(e.get("electrification") or "")
                if not family:
                    family = "diesel" if e.get("fuel") == "diesel" else "ice_p"
                kw = e.get("motor_kw") if family == "ev" else e.get("power_kw")
                kw = kw or e.get("power_kw") or e.get("motor_kw")
                box = cn.table_box(e.get("transmission_native"))
                engines.append([family, e.get("cc") or 0, [round(kw * 1.35962)] if kw else [],
                                ["m" if box == "m" else "a"] if box else [], sorted({e.get("drive")} - {None, ""}), None])
            out[f"{brand}|{model}|{gen}"].append([int(year.group()) if year else None, engines])
    return out


def main():
    cn = _cn()
    data = {"korea": korean(cn.kr), "china": chinese(cn)}
    lines = []
    for market, lists in data.items():
        body = ",\n".join(f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(sorted(v, key=lambda x: (x[0] or 0, json.dumps(x[1]))), ensure_ascii=False)}"
                          for k, v in sorted(lists.items()))
        lines.append(f' "{market}": {{\n{body}\n }}')
    with open(OUT, "w", encoding="utf8") as f:
        f.write("{\n" + ",\n".join(lines) + "\n}\n")
    print({k: len(v) for k, v in data.items()})


if __name__ == "__main__":
    main()
