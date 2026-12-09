#!/usr/bin/env python3
"""Merge the second Wikipedia pass of the Korean catalog (B61-ASIA, 2026-12-09) into data/model-kr-wiki.json.

The first pass (2026-12-08) collected generations and engines. The second pass, one file per group of makers
(scratchpad kr-struct-<group>.json, collected from ko / en Wikipedia through the MediaWiki API), adds what the
European catalog has and the Korean one did not: months of sale, facelift phases with months, engine years and
phases, bodies with doors and seats, trims by phase, model-year changes, special versions (LPG, taxi, rent, for
disabled drivers, van) — and models sold in Korea since 2010 that the first pass missed.

The engines of the first pass are kept as they were: a second-pass engine with the same name adds its fields to the
first-pass one; a new engine is added.

    python3 tools/kr_wiki_merge.py <folder with kr-struct-*.json>
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "model-kr-wiki.json")
NEW_FIELDS = ("start", "end", "phases", "model_years", "special_versions")


def key(row):
    return (row["brand"], row["model"], row.get("generation", ""))


def main():
    folder = sys.argv[1]
    old = json.load(open(OUT, encoding="utf8"))
    rows = old["rows"]
    index = {key(r): r for r in rows}
    added_models, added_gens, touched = set(), 0, 0
    for path in sorted(glob.glob(os.path.join(folder, "kr-struct-*.json"))):
        data = json.load(open(path, encoding="utf8"))
        for new in data["rows"] if isinstance(data, dict) else data:
            mine = index.get(key(new))
            if not mine:
                # A new generation: the detailed bodies and trims go to *_detail, the plain lists stay names.
                if new.get("bodies") and isinstance(new["bodies"][0], dict):
                    new["bodies_detail"] = new["bodies"]
                    new["bodies"] = list(dict.fromkeys(b.get("body", "") for b in new["bodies_detail"] if b.get("body")))
                if new.get("trims") and isinstance(new["trims"][0], dict):
                    new["trims_detail"] = new["trims"]
                    new["trims"] = list(dict.fromkeys(t.get("name", "") for t in new["trims_detail"] if t.get("name")))
                rows.append(new)
                index[key(new)] = new
                added_gens += 1
                if not any(r is not new and (r["brand"], r["model"]) == (new["brand"], new["model"]) for r in rows):
                    added_models.add((new["brand"], new["model"]))
                continue
            touched += 1
            for field in NEW_FIELDS:
                if new.get(field):
                    mine[field] = new[field]
            # Bodies: the second pass gives doors and seats; the first gave names only.
            if new.get("bodies") and isinstance(new["bodies"][0], dict):
                mine["bodies_detail"] = new["bodies"]
            if new.get("trims") and isinstance(new["trims"][0], dict):
                mine["trims_detail"] = new["trims"]
            engines = {e.get("name"): e for e in mine.get("engines") or []}
            for engine in new.get("engines") or []:
                ours = engines.get(engine.get("name"))
                if ours is None:
                    mine.setdefault("engines", []).append(engine)
                    continue
                for field in ("from", "to", "phases", "seats", "special"):
                    if engine.get(field) and not ours.get(field):
                        ours[field] = engine[field]
            for url in new.get("sources") or []:
                if url not in mine.setdefault("sources", []):
                    mine["sources"].append(url)
            if new.get("notes") and new["notes"] not in (mine.get("notes") or ""):
                mine["notes"] = ((mine.get("notes") or "") + " | " + new["notes"]).strip(" |")
    old["rows"] = rows
    old["source"] = (old.get("source") or "") + "; second pass (phases, engine years, bodies, seats, trims) 2026-12-09"
    json.dump(old, open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(f"{len(rows)} generations: {touched} updated, {added_gens} new ({len(added_models)} new models: "
          f"{sorted(added_models)})")


if __name__ == "__main__":
    main()
