"""Corrections checked by hand (data/model-engines-manual.json, B61 stage 28).

A fix sets values on every row that matches all its fields: "Версия" and "Кузов" by substring, the others exactly
(an empty value matches an empty cell). "Мягкий гибрид" in "set" is the mild hybrid checked by hand (B61 stage 29,
2026-11-13: the EU register disagreed): null — not a mild hybrid; {"since": 2020, "system": "48V", "optional": false} —
one from that year (optional: the same engine was sold without it). It runs last — after the confirmation and the version years — so a
checked value wins over what the sources say; the changed fields get "ручная проверка" in their confirmation
column and the reason in "Ручная проверка".

"Годы (проверено)" in "set" — the years of the generation (or of some of its bodies: a coupé and a cabriolet outlive
their saloon, Mercedes C205 / A205 until 03/2023, owner 2026-11-30): the page data make such rows a generation of their
own. A version whose own years ("Годы версии") were its generation's ("с / по: годы поколения") takes the new ones, and
none starts before the new start (Golf VI Cabriolet only from 2011).
"""
# "copy": true — the matched row stays and a copy of it gets "set": a version no source gives as a row of its own
# (Volvo XC40 B5 with 264 hp, 2026-12-25). "copy": "all" copies every matched row (Vito W447: the 2.0 beside the 2.1).
import collections
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "model-engines-manual.json")
SUBSTRING = {"Версия", "Кузов"}
STATUS = {"Объём, см³": "Подтверждение: мотор", "Мощность, л.с.": "Подтверждение: мотор", "Мощность, кВт": "Подтверждение: мотор", "Привод": "Подтверждение: привод",
          "Коробка": "Подтверждение: коробка", "Годы версии": "Подтверждение: годы версии",
          "Годы (проверено)": "Подтверждение: годы"}


def _matches(row, match):
    for column, value in match.items():
        cell = str(row.get(column, ""))
        if column in SUBSTRING:
            if value not in cell:
                return False
        elif cell != str(value):
            return False
    return True


def _mild(row, value, sources):
    if not value:
        row["Мягкий гибрид с"], row["Мягкий гибрид: источники"] = "", ""
        if row["Топливо: примечание"].startswith("мягкий"):
            row["Топливо: примечание"] = ""
        return
    system = f" {value['system']}" if value.get("system") else ""
    optional = "; бывает и без него — смотреть объявление" if value.get("optional") else ""
    row["Топливо: примечание"] = f"мягкий гибрид (MHEV{system}) — ручная проверка{optional}"
    row["Мягкий гибрид с"] = str(value["since"])
    row["Мягкий гибрид: источники"] = " · ".join(sources if isinstance(sources, list) else [sources])


def _generation_years(row, value):
    """New generation years: the version's own years follow where they were the generation's, and stay inside them."""
    old_from, _, old_to = str(row.get("Годы (проверено)", "")).partition("–")
    new_from, _, new_to = str(value).partition("–")
    v_from, _, v_to = str(row.get("Годы версии", "")).partition("–")
    source = row.get("Годы версии: откуда", "")
    if not v_from:
        return
    if "с: годы поколения" in source and v_from.strip() == old_from.strip() or v_from.strip().isdigit() and new_from.strip().isdigit() and int(v_from) < int(new_from):
        v_from = new_from
    if "по: годы поколения" in source and v_to.strip() == old_to.strip():
        v_to = new_to
    if v_to.strip().isdigit() and int(v_to) < int(v_from):
        v_to = v_from
    row["Годы версии"] = f"{v_from.strip()}–{v_to.strip()}"


def apply(rows):
    """Returns {reason: rows changed}; a fix that matches nothing is reported with 0 (a source changed)."""
    fixes = json.load(open(PATH, encoding="utf8"))["fixes"] if os.path.exists(PATH) else []
    counts = collections.OrderedDict()
    for row in rows:
        row.setdefault("Ручная проверка", "")
    for fix in fixes:
        changed = 0
        found = [row for row in rows if _matches(row, fix["match"])]
        if fix.get("copy"):
            found = [dict(row) for row in (found if fix["copy"] == "all" else found[:1])]
            rows.extend(found)
        for row in found:
            for column, value in fix["set"].items():
                if column == "Мягкий гибрид":
                    _mild(row, value, fix["source"])
                    continue
                if column == "Годы (проверено)":
                    _generation_years(row, value)
                row[column] = value
                if column == "Объём, см³":
                    row["Объём, л"] = f"{int(value) / 1000:.1f}"
                if column in STATUS:
                    row[STATUS[column]] = "ручная проверка"
            sources = " · ".join(fix["source"]) if isinstance(fix["source"], list) else fix["source"]
            row["Ручная проверка"] = "; ".join(filter(None, [row["Ручная проверка"], f"{fix['why']} ({sources})"]))
            changed += 1
        counts[fix["why"]] = counts.get(fix["why"], 0) + changed  # several fixes may share one reason
    return counts
