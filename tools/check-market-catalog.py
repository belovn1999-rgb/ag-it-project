#!/usr/bin/env python3
"""Cross-check of the market catalog (data/markets) against the makers' own lists, row by row (docs/MODEL-ASIA.md §6и).

Korea — the Korean price lists and catalogs of the maker; China — the makers' spec tables (配置表). Both are the files
the builders read (cache of the VIN Check chat and data/kr-price-facts, data/cn-tables). A list speaks only for its
generation and years; a row without such a list is «нет листа», not an error.

    python3 tools/check-market-catalog.py               -> counts and the rows that disagree
    python3 tools/check-market-catalog.py --all out.json
"""
import argparse
import collections
import glob
import importlib.util
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


market = _module("market_catalog", "build-market-catalog.py")

FAMILY = {"petrol": "ice_p", "diesel": "diesel", "lpg": "lpg", "hybrid_petrol": "hev", "hybrid_diesel": "hev",
          "plugin": "phev", "electric": "ev"}


def lists_of(market_name):
    """The lists of data/asia-maker-engines.json (tools/maker_lists.py) by the catalog's key parts."""
    return market.maker_lists(market_name)


def korean_key(key):
    return tuple(key.split(" > ", 2))


chinese_key = korean_key


def check_row(row, gen, model, lists):
    """(verdict, detail) of one catalog version against the lists of its generation and years."""
    _, fuel, cc, hp, _, box, drive = row[:7]
    # The version's own years when known, else the generation phase's: a list of another year proves nothing.
    own = row[10:12] if len(row) > 11 else (0, 0)
    first, last = own[0] or gen[2] or 0, own[1] or gen[3] or 2100
    mine = [(y, src, engines) for y, src, engines in lists if y is None or first <= y <= last]
    if not mine:
        return "нет листа", ""
    family = FAMILY[fuel]
    engines = [e for _, _, es in mine for e in es]
    same = [e for e in engines if e[0] == family and (family == "ev" or not cc or not e[1] or abs(e[1] - cc) <= 30)]
    if not same:
        return "такого мотора в листах нет", ""
    if hp:
        powered = [e for e in same if not e[2] or any(abs(hp - p) <= 0.03 * p for p in e[2])]
        if not powered:
            return "мощность другая", "в листах " + "/".join(str(p) for p in sorted({p for e in same for p in e[2]}))
        # A list figure 1-3 % away is another version or a slip in Wikipedia (Sportage hybrid 230 / 235).
        exact = [e for e in powered if not e[2] or any(abs(hp - p) <= 1 for p in e[2])]
        if not exact:
            return "мощность чуть другая", "в листах " + "/".join(str(p) for p in sorted({p for e in powered for p in e[2]}))
        same = exact
    if box:
        boxed = [e for e in same if not e[3] or box in e[3]]
        if not boxed:
            return "коробки нет", "в листах " + "/".join(sorted({b for e in same for b in e[3]}))
        same = boxed
    if drive:
        driven = [e for e in same if not e[4] or drive in market.letters(e[4], model)]
        if not driven:
            return "привода нет", "в листах " + "/".join(sorted({d for e in same for d in e[4]}))
    return "совпадает", ""


def check():
    out = []
    for name, lists, key_of in (("korea", lists_of("korea"), korean_key), ("china", lists_of("china"), chinese_key)):
        for path in sorted(glob.glob(os.path.join(market.OUT, name, "*.json"))):
            if path.endswith("index.json"):
                continue
            data = json.load(open(path, encoding="utf8"))
            for model, spec in data["models"].items():
                for i, (row, proof) in enumerate(zip(spec["versions"], spec["proof"])):
                    gen, key = spec["gens"][row[0]], spec["keys"][row[0]]
                    verdict, detail = check_row(row, gen, model, (lists.get(key_of(key)) or []))
                    out.append({"market": name, "make": data["make"], "model": model, "key": key, "phase": gen[1],
                                "years": gen[2:4], "index": i, "row": row, "verdict": verdict, "detail": detail,
                                "names": proof["names"]})
    return out


def missing(rows):
    """Engines the makers' lists name for a generation and no catalog version has: (market, key, family, cc, л.с.)."""
    have = collections.defaultdict(list)
    for r in rows:
        have[(r["market"], r["key"])].append(r["row"])
    out = []
    for name, lists, key_of in (("korea", lists_of("korea"), korean_key), ("china", lists_of("china"), chinese_key)):
        for (market_name, key), versions in sorted(have.items()):
            if market_name != name:
                continue
            seen = []
            for _, _, engines in (lists.get(key_of(key)) or []):
                for family, cc, powers, *_ in engines:
                    if not powers or any(f == family and abs(c - cc) <= 30 and any(abs(p - q) <= 0.03 * q for p in powers for q in ps)
                                         for f, c, ps in seen):
                        continue
                    seen.append((family, cc, powers))
                    if not any(FAMILY[v[1]] == family and (family == "ev" or not cc or not v[2] or abs(v[2] - cc) <= 30)
                               and (not v[3] or any(abs(v[3] - p) <= 0.03 * p for p in powers)) for v in versions):
                        out.append((name, key, family, cc, powers))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", help="write every checked row to this file")
    args = parser.parse_args()
    rows = check()
    for name in ("korea", "china"):
        mine = [r for r in rows if r["market"] == name]
        counts = collections.Counter(r["verdict"] for r in mine)
        print(f"== {name}: строк {len(mine)}; " + ", ".join(f"{k} {v}" for k, v in counts.most_common()))
        bad = collections.defaultdict(collections.Counter)
        for r in mine:
            if r["verdict"] not in ("совпадает", "нет листа"):
                bad[f"{r['make']} {r['model']}"][r["verdict"]] += 1
        for model, c in sorted(bad.items(), key=lambda kv: -sum(kv[1].values())):
            print(f"  {model}: " + ", ".join(f"{k} {v}" for k, v in c.most_common()))
    gaps = missing(rows)
    for name in ("korea", "china"):
        mine = [g for g in gaps if g[0] == name]
        print(f"== {name}: моторов из листов, которых нет в каталоге: {len(mine)} "
              f"(поколений {len({g[1] for g in mine})})")
    if args.all:
        json.dump(rows, open(args.all, "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
