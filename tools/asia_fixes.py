"""Corrections of the Wikipedia voice (data/asia-fixes.json), applied by both Asian builders before the matching, so
that a new Wikipedia export does not bring the error back. Each correction names its sources. An empty `replace` drops
a version that was not sold on this market. `add` puts in an engine the maker's own list names and Wikipedia does not:
Wikipedia is not a voice for any of its fields."""

import json
import os

FIXES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "asia-fixes.json")


FIELDS = {"мощность": ("ps", "kw"), "коробка": ("gearbox",), "привод": ("drive",)}


def demote(status, engine):
    """A corrected value did not come from Wikipedia: take that voice off the field, so that the source of the
    correction is not counted twice («Википедия + каталог» for a figure read in the catalogue)."""
    added = engine.get("added")
    for name, keys in dict(FIELDS, **({"мотор": ()} if added else {})).items():
        if not added and not set(keys) & set(engine.get("fixed") or []):
            continue
        if added and not status.get(name):
            continue
        voices = [v for v in status.get(name, "").partition(": ")[2].split(" + ") if v and not v.startswith("Википедия")]
        if len(voices) > 1:
            status[name] = "подтверждено: " + " + ".join(voices)
        else:
            status[name] = "одна база: " + (voices[0] if voices else "исправление по asia-fixes.json")


def apply(wiki, market, path=FIXES):
    """Replaces the named engine by its corrected copies; stops loudly when a correction no longer finds its engine."""
    with open(path, encoding="utf8") as f:
        fixes = [x for x in json.load(f) if x["market"] == market]
    for fix in fixes:
        found = False
        for gen in wiki:
            if (gen["brand"], gen["model"], gen.get("generation", "")) != (fix["brand"], fix["model"], fix["generation"]):
                continue
            if "add" in fix:
                found = True
                gen["engines"] = (gen.get("engines") or []) + [
                    dict(e, added=True, sources=" ".join(fix["sources"]), source_name=fix.get("source_name", ""))
                    for e in fix["add"]]
                continue
            engines = []
            for engine in gen.get("engines") or []:
                if engine.get("name") == fix["engine"]:
                    found = True
                    for change in fix["replace"]:
                        changed = [k for k, v in change.items() if engine.get(k) not in (None, "", v)]
                        engines.append(dict(engine, **change, fixed=changed))
                else:
                    engines.append(engine)
            gen["engines"] = engines
        if not found:
            raise SystemExit(f"asia-fixes.json: не найдено «{fix.get('engine') or fix['generation']}» ({fix['brand']} {fix['model']})")
    return wiki
