#!/usr/bin/env python3
"""Trim and package names from the VIN Check price lists of the platform (B61 stage 39, owner 2026-12-07).

The platform's «VIN Check» keeps official price lists of many models (platform/resources/data/vin-options,
`sources.json` + one JSON per list; collected by the VIN chat, the list keeps growing). A list names the model's
equipment lines as its columns («Style · XCELLENCE · FR», «Momentum · Inscription · R-Design») and its line packages
as options («S line Sportpaket», «AMG Line Exterieur», «M Sportpaket»). Both confirm a trim of our table: the
maker's own document is a source independent of Wikipedia and ADAC. Nothing is fetched — the files are read as
they are in the platform checkout.

    python3 tools/collect-trims-vin.py [--vin-options <platform>/resources/data/vin-options]
        -> data/model-trims-vin.json

Lists without column names (columns «#1», «#2» — the VIN parser did not keep the header) give only their packages.
"""
import argparse
import glob
import json
import os
import re
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "model-trims-vin.json")
DEFAULT = os.path.expanduser("~/cloude/mantexlab-tools-models/platform/resources/data/vin-options")
# Option kinds that can name an equipment line; paint, wheels, upholstery and services cannot.
LINE_KINDS = {"package", "model", "base"}
BRAND = {"MINI": "Mini", "Mercedes-AMG": "Mercedes-Benz", "Citroën": "Citroen", "Škoda": "Skoda"}
# VIN model names our table spells another way.
ALIAS = {("Mini", "3-Türer"): "Cooper", ("Fiat", "500e"): "500", ("Volkswagen", "California"): "T6",
         ("Volkswagen", "Multivan"): "T6", ("Mercedes-Benz", "Mercedes-AMG GT 4-Türer Coupé"): "AMG GT"}


def key(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def page_models():
    out = {}
    for path in glob.glob(os.path.join(ROOT, "src", "model-specs", "*.js")):
        if not path.endswith("index.js"):
            out.update(json.loads(re.search(r"=\s*(\{.*\});?\s*$", open(path, encoding="utf8").read(), re.S).group(1)))
    return out


def our_models(brand, vin_model, catalog):
    """VIN «A4 Limousine / A4 Avant», «GLC SUV», «3er GT» -> our models whose name starts one of its parts."""
    if (brand, vin_model) in ALIAS:
        return [ALIAS[(brand, vin_model)]]
    found = []
    ours = [m for b, m in catalog if b == brand]
    for part in re.split(r"\s*/\s*", vin_model):
        part = re.sub(r"^(?:Mercedes-AMG|MINI|BMW|Der neue|Die neue|Nouveau SUV|Nouvelle|Nouveau)\s+", "", part, flags=re.I)
        part_key = re.sub(r"^(\d)er\b", r"\1", key(part))  # BMW «3er» -> our «3»
        best, best_len = None, 0
        for model in ours:
            for name in re.split(r"\s*/\s*", re.sub(r"\s*\(.*?\)", "", model)):
                model_key = key(name)
                squash, part_squash = model_key.replace(" ", ""), part_key.replace(" ", "")
                words = part_key.split()
                # «RAV4» ~ «RAV 4», «DS 3» ~ «DS3», «Ceed Sportswagon» ~ «Ceed»: whole words from the start.
                if model_key and any("".join(words[:n]) == squash for n in range(1, len(words) + 1)) and len(squash) > best_len:
                    best, best_len = model, len(squash)
        if best and best not in found:
            found.append(best)
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vin-options", default=DEFAULT)
    args = parser.parse_args()
    catalog = {tuple(k.split("|", 1)) for k in page_models()}
    rows, unmatched = [], []
    for source in json.load(open(os.path.join(args.vin_options, "sources.json"), encoding="utf8")):
        data = json.load(open(os.path.join(args.vin_options, source["file"]), encoding="utf8"))
        brand = BRAND.get(data["brand"], data["brand"])
        models = our_models(brand, data["model"], catalog)
        if not models:
            unmatched.append(f"{data['brand']} | {data['model']}")
            continue
        columns = [label for label in (data.get("columns") or {}).values() if not label.startswith("#")]
        packages = []
        for option in data.get("options", []):
            if option.get("kind") in LINE_KINDS and option.get("name") and option["name"] not in packages:
                packages.append(option["name"])
        applies = data.get("applies") or {}
        for model in models:
            rows.append({
                "brand": brand, "model": model, "id": source["id"], "market": data.get("market"),
                "from": applies.get("from"), "to": applies.get("to"), "valid_from": data.get("valid_from"),
                "columns": columns, "packages": packages, "source": data.get("source") or source.get("url"),
            })
    with open(OUT, "w", encoding="utf8") as handle:
        json.dump({"note": "из прайс-листов VIN Check платформы (resources/data/vin-options)", "rows": rows,
                   "unmatched": sorted(set(unmatched))}, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    print(f"lists={len(rows)} models={len({(r['brand'], r['model']) for r in rows})} with columns="
          f"{sum(1 for r in rows if r['columns'])} unmatched={len(set(unmatched))}")
    for line in sorted(set(unmatched)):
        print("  нет модели:", line)


if __name__ == "__main__":
    main()
