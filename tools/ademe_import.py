#!/usr/bin/env python3
"""ADEME (France) car labelling → data/ademe-vehicles.json: the gearbox and all-wheel drive of an engine (B61, plan
«основные марки ≥ 90–95 %», 2026-12-07).

ADEME publishes, under the Licence Ouverte / Etalab (reuse allowed with the source named), every new car version
sold in France with its maker, model, commercial description, fuel, maximum power in kW and gearbox («M 6», «A 7»,
«V» continuous, «D» dual clutch) — the archive «Émissions de CO2 et de polluants des véhicules commercialisés en
France» (data.gouv.fr, editions 2011–2015) and «ADEME - Car Labelling» (data.ademe.fr, the market now, with cm³).
An official register, independent of ADAC, autocentrum and ultimatespecs. Kept: our make and model (the same name
matcher as EEA and EPA, tools/foreign_names.py), the year of the edition, fuel, kW, litres of the description
(«1.6 TDI»), cm³ (now only), the gearboxes and whether the description names all-wheel drive («4MOTION»,
«QUATTRO», «4X4»…).

    uv run --with xlrd python3 tools/ademe_import.py ~/.cache/autogood/registries
"""
import collections
import csv
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from foreign_names import Matcher, make_key  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "ademe-vehicles.json")
AWD = re.compile(r"\b(4X4|4MOTION|QUATTRO|XDRIVE|4MATIC|AWD|ALL4|4WD|ALLGRIP|ALL ?TRACK|Q4|E-FOUR|4XE|4X4I|"
                 r"INTELLIGENT AWD|I-AWD|ALLRAD|TRACTION INTEGRALE|INTEGRALE)\b", re.I)
LITRES = re.compile(r"(?<![\d.,])(\d[.,]\d)(?![\d.,])")


def fuel(code):
    """ADEME fuel -> p (petrol, also a mild or full hybrid without plug), d, phev, ev, lpg, cng; full hybrid -> *_h."""
    code = (code or "").strip().upper()
    if code in ("GO", "GAZOLE"):
        return "d"
    if code in ("GH", "GAZ+ELEC HNR"):
        return "d_h"
    if code in ("EH", "ESS+ELEC HNR"):
        return "p_h"
    if code in ("EE", "ELEC+ESSENC HR", "ELEC+GAZOLE HR"):
        return "phev"
    if code in ("EL", "ELECTRIC"):
        return "ev"
    if "GP" in code or "G.P.L" in code:
        return "lpg"
    if "GN" in code:
        return "cng"
    if code in ("ES", "ESSENCE", "FE", "SUPERETHANOL"):
        return "p"
    return ""


def gearbox(code):
    code = (code or "").strip().upper()
    if code.startswith(("M", "MECANIQUE")):
        return "m"
    if code[:1] in ("A", "V", "D", "S") or code.startswith(("AUTOMATIQUE", "VARIATION")):
        return "a"
    return ""


def number(text):
    try:
        return float(str(text).replace(",", ".").strip() or 0)
    except ValueError:
        return 0.0


def editions(folder):
    """(year, rows of dicts with make, model, name, fuel, kw, box, cm3)."""
    import xlrd  # uv run --with xlrd

    def from_csv(path, encoding="latin1"):
        return list(csv.DictReader(open(path, encoding=encoding, errors="replace"), delimiter=";"))

    def pick(row, *names):
        for name in names:
            for key, value in row.items():
                if key and key.strip().lower() == name.lower():
                    return value
        return ""

    for path in sorted(glob.glob(os.path.join(folder, "ademe-20*", "*"))):
        year = int(re.search(r"ademe-(20\d\d)", path).group(1))
        if path.endswith(".xls"):
            sheet = xlrd.open_workbook(path).sheet_by_index(0)
            head = [str(c).strip() for c in sheet.row_values(0)]
            rows = [dict(zip(head, sheet.row_values(i))) for i in range(1, sheet.nrows)]
        else:
            rows = from_csv(path)
        out = []
        for row in rows:
            out.append({
                "make": pick(row, "lib_mrq", "lib_mrq_doss", "Marque", "MARQUE"),
                "model": pick(row, "lib_mod_doss", "Modèle dossier", "Modele dossier"),
                "model2": pick(row, "lib_mod", "mod_utac", "Modèle UTAC", "MODELE VERSION"),
                "name": pick(row, "dscom", "Désignation commerciale", "MODELE VERSION"),
                "fuel": pick(row, "typ_cbr", "cod_cbr", "energ", "Carburant", "carburant"),
                "kw": number(pick(row, "puiss_max", "Puissance maximale (kW)", "puissance reelle")),
                "box": pick(row, "typ_boite_nb_rapp", "Boîte de vitesse", "bv"), "cm3": 0,
            })
        yield year, out
    now = os.path.join(folder, "ademe-cl.csv")
    if os.path.exists(now):
        rows = from_csv(now, "utf-8-sig")
        yield 2026, [{"make": r["Marque"], "model": r["Libellé modèle"], "model2": r["Modèle"],
                      "name": r["Description Commerciale"], "fuel": r["Energie"], "kw": number(r["Puissance maximale"]),
                      "box": r["Type de boite"], "cm3": int(number(r["Cylindrée"]))} for r in rows]


def main(folder):
    ours = list(csv.DictReader(open(os.path.join(ROOT, "data", "model-engines.csv"), encoding="utf-8-sig"), delimiter=";"))
    matcher = Matcher(ours)
    our_make = {make_key(r["Марка"]): r["Марка"] for r in ours}
    lines = collections.defaultdict(lambda: [set(), set()])
    seen = collections.Counter()
    for year, rows in editions(folder):
        for row in rows:
            seen["all"] += 1
            key = make_key(row["make"])
            kind, box = fuel(row["fuel"]), gearbox(row["box"])
            if key not in our_make or not kind or not row["kw"]:
                continue
            model = (matcher.model(row["make"], row["model"]) or matcher.model(row["make"], row["model2"])
                     or matcher.model(row["make"], row["name"]))
            if not model:
                seen["no model"] += 1
                continue
            litres = LITRES.search(row["name"] or "")
            entry = lines[(our_make[key], model, year, round(row["kw"]), float(litres.group(1).replace(",", ".")) if litres else 0,
                           row["cm3"], kind)]
            if box:
                entry[0].add(box)
            entry[1].add("4" if AWD.search(" ".join((row["name"], row["model2"]))) else "2")
            seen["kept"] += 1
    json.dump({"source": "ADEME (France): «Émissions de CO2 et de polluants des véhicules commercialisés en France» "
                         "2011–2015 (data.gouv.fr) and «ADEME - Car Labelling» (data.ademe.fr); Licence Ouverte / Etalab",
               "fields": ["make", "model", "year", "kw", "litres", "cm3", "fuel", "gearboxes", "drives"],
               "rows": [[*k, "".join(sorted(b)), "".join(sorted(d))] for k, (b, d) in sorted(lines.items())]},
              open(OUT, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{dict(seen)} -> {len(lines)} lines of our models -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/.cache/autogood/registries"))
