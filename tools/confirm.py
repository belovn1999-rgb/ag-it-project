#!/usr/bin/env python3
"""How confirmed each value of the engine table is (B61 stages 16, 17 and 20, owner 2026-10-23).

"Confirmed" = two independent sources agree (owner): autocentrum.pl, ultimatespecs.com, the ADAC catalog,
Wikipedia (the facelift years of tools/collect-facelifts-wiki.py and the hand-checked
data/model-facelifts-manual.json both quote it, so they are one source). One source is "одна база"; a value the
build worked out is "вывод" (a manual version because an automatic twin exists, the drive "as the model"), or
"правило" (an electric car or a hybrid is automatic); nothing is "нет".

Per row, five columns (tools/build-model-engine-table.py calls confirm() after the merge):
- "Подтверждение: мотор" — fuel, power, displacement: the other database has the same engine in this generation
  (tools/autocentrum.py engine_found(), both ways);
- "Подтверждение: годы" — the generation's first and last year: two sources within a year (stage 34: Wikipedia's
  infoboxes too, data/model-years-wiki.json);
- "Подтверждение: фаза" — the facelift year the phase rests on (ultimatespecs' facelift generation or body,
  autocentrum's "Facelifting" bodies, Wikipedia), or no facelift at all (Wikipedia by hand + autocentrum);
- "Подтверждение: коробка", "Подтверждение: привод" — where the value came from, plus autocentrum's options for
  that engine when the row is not autocentrum's own.
Stage 17 (2026-10-24): the ADAC catalog is the third source (tools/adac_check.py, data/adac-versions.json) for
the engine, the years, the facelift, an automatic and all-wheel drive; the row's ADAC twin goes to "ADAC: версия".
Stage 20: "Рынок" = "нет в Польше и Германии" for a generation only ultimatespecs has, of a model autocentrum or ADAC
knows (or one we call "вне ЕС"); tools/build-model-specs.py leaves its versions out of the page's engines.
docs/MODEL-CONFIRMATION.md sums it up by field, source and brand.
"""
import collections
import json
import os
import re

import adac_check
import autocentrum
import register_check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLUMNS = ["Подтверждение: мотор", "Подтверждение: годы", "Подтверждение: фаза", "Подтверждение: коробка",
           "Подтверждение: привод"]
# Stage 17 (2026-10-24): the ADAC twin of the row ("BMW 118i Steptronic 2015-03…2017-06"), the evidence by hand.
ADAC_COLUMN = "ADAC: версия"
# Stage 20 (2026-10-24, owner 2026-10-23: versions not for Europe go under the line, stay in the table): a
# generation only ultimatespecs has, of a model autocentrum.pl (Poland) or ADAC (Germany) knows.
MARKET_COLUMN = "Рынок"
# 2026-10-28: the gearbox / drive of the row is not confirmed and the ADAC twin's version page states another one
# (data/adac-details.json) — a value to check by hand, not changed by itself.
DIFF_COLUMN = "ADAC: другое"
# Owner 2026-10-29: where ours is only worked out (a name, a sibling version, a rule) and every ADAC version of the
# engine states one other value, the row takes ADAC's; the value it had goes to this column.
FIXED_COLUMN = "ADAC: исправлено"
FROM_ADAC = "ADAC: все версии мотора"
# Owner 2026-11-06: one source states ours, every ADAC version of the engine another, and no other version of the
# generation in our table has ours confirmed, at most 3 rows have it at all, the name does not say it (4x4, Twin,
# RWD, DSG…) — ours is the source's slip (Audi A1 "задний", BMW X5 E70 "механика"): ADAC's value.
ODD_ROWS = 3
DIFF_PARTS = re.compile(r"; (?=(?:коробка|привод) — у ADAC)")
ODD_NAME = {"Привод": re.compile(r"4x4|4x2|4motion|quattro|xdrive|sdrive|4matic|awd|rwd|fwd|2wd|4wd|all4|allgrip|"
                                 r"alltrack|allroad|cross country|scout|4drive|e-four|twin|dual motor|\bed4\b", re.I),
            "Коробка": re.compile(r"dsg|s tronic|tiptronic|steptronic|cvt|automat|edc|powershift|eat\d|tct|dct|"
                                  r"g-tronic|7g|9g|multitronic|xtronic|hybrid|electric|elektryczny|kwh", re.I)}
# Checked by hand 2026-11-06 — ours is right or both are sold: kept, "ADAC: другое" stays.
ODD_KEEP = {("Nissan", "X-Trail II", "X-Trail II 2.0"), ("Skoda", "Octavia I", "Octavia Kombi 1.6 MPI"),
            ("Skoda", "Octavia I", "Octavia Hatchback 1.6 MPI"), ("Jeep", "Compass I", "Compass SUV 2013 2.0"),
            # 2026-11-13 (stage 33): the Combi 4x4 1.9 TDI 101 PS was sold; ADAC lists only the front-drive Tour.
            ("Skoda", "Octavia I", "Octavia Kombi 1.9 TDI")}
ODD_KEEP_MAKES = {"Genesis"}
CODE_WORDS = {"m": "механика", "a": "автомат", "f": "передний", "r": "задний", "4": "полный"}
DIFF_SCOPE = re.compile(r"^(коробка|привод) — у ADAC (.+?) \((все|прочитано \d+ из) (\d+) версий")
NOT_HERE = "нет в Польше и Германии"
NO_EPA = "_без EPA: "  # a work field: the status without EPA, for ADAC's corrections (not written)
# Where a gearbox / drive came from ("Коробка: откуда", "Привод: откуда") -> the source that states it
# (None: the row's own source, its version name).
STATED = {"autocentrum": "autocentrum", "autocentrum (у двигателя одна коробка)": "autocentrum",
          "со страницы версии": "ultimatespecs", "ultimatespecs": "ultimatespecs", "adac": "adac", FROM_ADAC: "adac",
          "из названия": None, "из названия (4x2/2WD)": None, "из названия (sDrive)": None}
RULES = {"по правилу (гибрид/электро)": "электро и гибрид — автомат", "по правилу (модель только 4x4)": "модель только 4x4"}
LIFT_STAGES = re.compile(r"^(рестайлинг|обновление)")


def _load(name):
    path = os.path.join(ROOT, "data", name)
    return json.load(open(path, encoding="utf8")) if os.path.exists(path) else {}


def _status(sources, fallback=""):
    sources = sorted(s for s in sources if s)
    if len(sources) >= 2:
        return "подтверждено: " + " + ".join(sources)
    if sources:
        return "одна база: " + sources[0]
    return fallback or "нет"


def _twin(row, others):
    """An engine of another database in the same generation: same fuel family, power within 3 KM (2 kW),
    displacement within 0.15 l (autocentrum.engine_found the other way round)."""
    fuel = autocentrum.FAMILY[autocentrum.OUR_FUEL.get(row["Топливо"], "petrol")]
    hp, kw = int(row["Мощность, л.с."] or 0), int(row["Мощность, кВт"] or 0)
    litres = float(row["Объём, л"] or 0)
    for other in others:
        if autocentrum.FAMILY[autocentrum.OUR_FUEL.get(other["Топливо"], "petrol")] != fuel:
            continue
        if abs(int(other["Мощность, л.с."] or 0) - hp) > 3 and abs(int(other["Мощность, кВт"] or 0) - kw) > 2:
            continue
        if litres and other["Объём, л"] and abs(float(other["Объём, л"]) - litres) > 0.15:
            continue
        return True
    return False


def _years(rows):
    """First and last year a database gives a generation ("Годы (источник)" of its rows; None = still made)."""
    spans = [span for span in (autocentrum.our_years(r["Годы (источник)"]) for r in rows) if span[0]]
    if not spans:
        return None
    return min(s for s, _e in spans), (None if any(e is None or e >= 2025 for _s, e in spans) else max(e for _s, e in spans))


# Stage 33: a phase of the same generation a database lists apart ("Leon 3" and "Leon 3 2017").
PHASE_TAIL = re.compile(r"\s*(?:\(?\d{4}\)?|facelift|restyling|phase \d|lci)$", re.I)


def _their_span(matched, gen):
    """The years another database gives our generation: its closest generation, together with the phases of it it
    lists as generations of their own (ultimatespecs "Leon 3" 2013–2016 + "Leon 3 2017" 2016–2020); a neighbour of
    another name (Astra H + Astra J) stays apart."""
    closest = min(matched, key=lambda g: abs(g["from"] - gen["from"]))
    base = PHASE_TAIL.sub("", str(closest.get("name") or ""))
    group = [g for g in matched if base and PHASE_TAIL.sub("", str(g.get("name") or "")) == base]
    # Only around a generation of that very name ("Leon 3"): "Mondeo 2007" and "Mondeo 2014" are two generations.
    if not any(str(g.get("name") or "") == base for g in group):
        group = [closest]
    return min(g["from"] for g in group), (None if any(g["to"] is None for g in group) else max(g["to"] for g in group))


def _same_years(a, b):
    end_a, end_b = a[1] or 2026, b[1] or 2026
    return abs(a[0] - b[0]) <= 1 and abs(end_a - end_b) <= 1


def _evidence(models, gens, source, firsts=None):
    """(found {id(row)}, options {id(row): {(gearbox, drive)}}, generations {(brand, label, code): [their gens]}) of one
    database in autocentrum's shape, compared with our rows of the other sources (tools/autocentrum.py engine_found)."""
    found, options, their_gens = set(), collections.defaultdict(set), collections.defaultdict(list)
    for model in models:
        key = (model["brand"], model["label"])
        for gen_of_theirs in autocentrum.group_body_level(model["generations"]):
            matched = autocentrum.match_gens(gen_of_theirs, gens.get(key, {}))
            for gen in matched:
                their_gens[(*key, gen["code"])].append(gen_of_theirs)
            ours = [item for gen in matched for item in gen["rows"] if item["src"].get("Источник") != source]
            for body in gen_of_theirs["bodies"]:
                for engine in body["engines"]:
                    if engine.get("to") and engine["to"] < autocentrum.SINCE:
                        continue
                    for item in autocentrum.engine_found(engine, ours, model["brand"]):
                        found.add(id(item["src"]))
                        options[id(item["src"])] |= {autocentrum.config_parts(c) for c in engine.get("configs", [])}
                        # The engine's own first year in that database («Produkowany od 2016» at autocentrum, the
                        # version's year at ultimatespecs) — a second voice for the row's start (tools/version_years.py).
                        if firsts is not None and engine.get("from"):
                            firsts[id(item["src"])].append((source, engine["from"]))
    return found, options, their_gens


# 2026-11-07: the check's version lists carry no gearbox or drive ("configs": []). The version's own page, when read
# (tools/enrich-model-versions.py --check), states both; else the name, only where it says so ("4Motion", "xDrive",
# "Automatic", "DSG"). A name without such a word says nothing (not "manual", not "front").
US_AUTO = re.compile(r"\b(automatic|auto|aut\.?|dsg|s ?tronic|tiptronic|steptronic|multitronic|powershift|edc|eat\d|"
                     r"dct|cvt|xtronic|7g-tronic|9g-tronic|g-tronic|pdk|geartronic|e-cvt)\b", re.I)
US_AWD = re.compile(r"\b(4motion|quattro|xdrive|4matic|4x4|awd|4wd|all4|allgrip|4drive|e-four|q4|all-wheel)\b", re.I)


def _with_configs(models, pages):
    for model in models:
        for gen in model["generations"]:
            for body in gen["bodies"]:
                for engine in body["engines"]:
                    if engine.get("configs"):
                        continue
                    page = pages.get(engine.get("url", ""))
                    if page:
                        box = (page.get("transmission") or page.get("gearbox") or "").lower()
                        gearbox = "manualna" if box.endswith("manual") else "automatyczna" if box else ""
                        drive = {"FWD": "FWD", "RWD": "RWD", "AWD": "AWD", "4WD": "AWD"}.get(page.get("drive", ""), "")
                    else:
                        name = engine.get("name") or engine.get("text") or ""
                        gearbox = "automatyczna" if US_AUTO.search(name) else ""
                        drive = "AWD" if US_AWD.search(name) else ""
                    if gearbox or drive:
                        # In autocentrum's words (autocentrum.config_parts): a part not stated stays "".
                        engine["configs"] = [f"{gearbox or '-'} {drive}".strip()]
    return models


def confirm(rows, ac):
    """Fill COLUMNS in every row (rows edited in place); returns {column: Counter of statuses}."""
    for row in rows:
        for column in COLUMNS + [ADAC_COLUMN, MARKET_COLUMN, DIFF_COLUMN, FIXED_COLUMN]:
            row[column] = ""
    gens = autocentrum.our_generations(rows)
    adac_rows, adac_gens = adac_check.evidence(rows)
    one_drive = _adac_one_drive(adac_gens)
    # autocentrum: its engines found in our rows of other sources, their gearbox / drive options, its generations.
    autocentrum_models = [m for m in ac.get("models", []) if m.get("source") not in ("ultimatespecs", "adac")]
    other_firsts = collections.defaultdict(list)
    found, options, ac_gens = _evidence(autocentrum_models, gens, "autocentrum", other_firsts)
    # ultimatespecs read again for the models we have from autocentrum or ADAC only (owner 2026-10-25,
    # tools/crawl-ultimatespecs-models.py --check): the same comparison, for the rows of the other sources.
    us_models = _with_configs(_load("ultimatespecs-check.json").get("models", []), _load("model-version-details.json"))
    us_found, us_options, us_gens = _evidence(us_models, gens, "ultimatespecs", other_firsts)
    # Official registers (stage 27): the EU's new-car register for the engine, the US EPA for gearbox and drive.
    eea = register_check.eea_engines(rows)
    epa = register_check.epa_options(rows)
    ademe = register_check.ademe_options(rows)
    vca = register_check.vca_options(rows)
    # 2026-12-26: the Netherlands' register, which axles drive the cars (tools/rdw_drive_import.py).
    rdw_drive = register_check.rdw_drives(rows)
    rear_generations = {(r["Марка"], r["Модель"], r["Поколение"]) for r in rows if r["Привод"] == "задний"}
    awd_models = {(r["Марка"], r["Модель"]) for r in rows if r["Привод"] == "полный"}
    listed = _listing_gearboxes(rows)

    wiki = {key: value["year"] for key, value in _load("model-facelifts-wiki.json").items() if value.get("accepted")}
    # Stage 34: the generation's production years from the infoboxes of Wikipedia (tools/collect-years-wiki.py).
    wiki_years = {key: tuple(value["span"]) for key, value in
                  _load("model-years-wiki.json").get("generations", {}).items() if value.get("span")}
    manual = {key: value["year"] for key, value in _load("model-facelifts-manual.json").items()}
    # 2026-12-07: the facelift year of the largest one-source generations, read by hand in Wikipedia
    # (data/model-facelifts-check.json) — a voice when it agrees within a year, never a value of its own.
    # «by»: Википедия (default), производитель (the maker's press site) or пресса (a motoring publication).
    wiki_check = {key: (value["year"], value.get("by") or "Википедия", value.get("also", [])) for key, value in
                  _load("model-facelifts-check.json").get("generations", {}).items() if isinstance(value["year"], int)}
    # «year»: null — the source says the generation had no facelift (Seat Leon IV: only the Cupra got a new face).
    no_lift_check = {key: value.get("by") or "Википедия" for key, value in
                     _load("model-facelifts-check.json").get("generations", {}).items() if value["year"] is None}

    facelift_doubts = []

    def wiki_year(row):
        """(known, year) — Wikipedia's facelift year of the row's generation (None: Wikipedia says none)."""
        for model in (row["Модель"], row["Модель mobile.de"]):
            key = f"{row['Марка']}|{model}|{row['Поколение']}"
            if key in manual:
                return True, manual[key]
            if key in wiki:
                return True, wiki[key]
        return False, None

    for (brand, label), model_gens in gens.items():
        for code, gen in model_gens.items():
            items = [item["src"] for item in gen["rows"]]
            by_source = collections.defaultdict(list)
            for row in items:
                by_source[row.get("Источник", "ultimatespecs")].append(row)
            adac_years = adac_gens.get((brand, label, code))
            # ADAC's added rows carry our phase's years: its own span is the generation pages' (below).
            matched = ac_gens.get((brand, label, code), [])
            # Years: what each database gives the generation.
            # A model whose autocentrum years we corrected (autocentrum.GENERATION_FIXES, stage 33): its rows carry our
            # years, autocentrum's own are its generation's (Sprinter III 2006–2023 there) — not a second voice for ours.
            fixed = (brand, label) in {(b, m) for b, m, _name in autocentrum.GENERATION_FIXES}
            spans = {source: span for source, source_rows in by_source.items()
                     if (span := _years(source_rows)) and not (source == "adac" and adac_years)
                     and not (source == "autocentrum" and fixed)}
            if matched and "autocentrum" not in spans:
                spans["autocentrum"] = _their_span(matched, gen)
            adac = adac_gens.get((brand, label, code))
            if adac and "adac" not in spans:
                spans["adac"] = adac["span"]
            us_matched = us_gens.get((brand, label, code), [])
            if us_matched and "ultimatespecs" not in spans:
                spans["ultimatespecs"] = _their_span(us_matched, gen)
            if f"{brand}|{label}|{code}" in wiki_years:
                spans["Википедия"] = wiki_years[f"{brand}|{label}|{code}"]
            agree = set()
            for a in spans:
                for b in spans:
                    if a < b and _same_years(spans[a], spans[b]):
                        agree |= {a, b}
            years = _status(agree) if agree else _status(set(list(spans)[:1]))
            # Phase: the facelift year and who states it.
            lifts = sorted(gen["lifts"])
            split = any(LIFT_STAGES.match(r["Этап"]) or r["Этап"] == "дорестайлинг" for r in items)
            known, wiki_lift = wiki_year(items[0])
            if not lifts and known and wiki_lift:
                lifts = [wiki_lift]  # the year only Wikipedia gives (the page shows it, the versions stay one phase)
            if not lifts and adac and adac["lifts"]:
                lifts = adac["lifts"][:1]  # ADAC's facelift page inside a generation we keep whole
            if lifts:
                lift = lifts[0]
                said = set()
                for row in by_source.get("ultimatespecs", []):
                    stage = re.match(r"рестайлинг \((\d{4})\)", row["Этап"])
                    start = int(stage.group(1)) if stage else autocentrum.our_years(row["Годы (источник)"])[0] \
                        if LIFT_STAGES.match(row["Этап"]) else None
                    if start and abs(start - lift) <= 1:
                        said.add("ultimatespecs")
                if any(abs(year - lift) <= 1 for g in us_matched for year in autocentrum.facelift_years(g)):
                    said.add("ultimatespecs")
                if any(abs(year - lift) <= 1 for g in matched for year in autocentrum.facelift_years(g)) or \
                        any(abs(int(r["Рестайлинг, год"] or 0) - lift) <= 1 for r in by_source.get("autocentrum", [])):
                    said.add("autocentrum")
                if known and wiki_lift and abs(wiki_lift - lift) <= 1:
                    said.add("Википедия")
                checked, by, also = wiki_check.get(f"{brand}|{items[0]['Модель']}|{items[0]['Поколение']}", (None, None, []))
                if checked and any(abs(year - lift) <= 1 for year in [checked, *also]):
                    said.add(by)
                elif checked:
                    facelift_doubts.append((brand, items[0]["Модель"], items[0]["Поколение"], lift, f"{checked} ({by})"))
                if any(LIFT_STAGES.match(r["Этап"]) for r in by_source.get("adac", [])) or \
                        (adac and any(abs(year - lift) <= 1 for year in adac["lifts"])):
                    said.add("adac")
                phase = _status(said, "вывод: год рестайлинга без источника")
                if not split:
                    phase += " (год есть, версии не разделены)"
            elif (known and wiki_lift is None) or adac:
                checked, by, _also = wiki_check.get(f"{brand}|{items[0]['Модель']}|{items[0]['Поколение']}", (None, None, []))
                if checked:
                    facelift_doubts.append((brand, items[0]["Модель"], items[0]["Поколение"], None, f"{checked} ({by})"))
                # No facelift: Wikipedia by hand, ADAC (its generation has no facelift page), autocentrum (none
                # of its bodies is "Facelifting") — autocentrum alone is no statement.
                said = ({"Википедия"} if known else set()) | ({"adac"} if adac else set())
                said |= {no_lift_check[k] for k in [f"{brand}|{items[0]['Модель']}|{items[0]['Поколение']}"] if k in no_lift_check}
                if said and matched and not any(autocentrum.facelift_years(g) for g in matched):
                    said.add("autocentrum")
                phase = _status(said) + " (без рестайлинга)"
            else:
                phase = "нет данных о рестайлинге"
            for row in items:
                row["Подтверждение: годы"], row["Подтверждение: фаза"] = years, phase

    # Models autocentrum or ADAC know (a generation of them missing there says something).
    known_models = {(b, l) for (b, l, _c) in list(ac_gens) + list(adac_gens)}
    known_models |= {(r["Марка"], r["Модель"]) for r in rows if r.get("Источник") in ("autocentrum", "adac")}
    # Engine, gearbox, drive: per row.
    by_gen = collections.defaultdict(lambda: collections.defaultdict(list))
    for row in rows:
        by_gen[(row["Марка"], row["Модель"], row["Поколение"])][row.get("Источник", "ultimatespecs")].append(row)
    for row in rows:
        source = row.get("Источник", "ultimatespecs")
        engine = {source}
        if source != "autocentrum" and id(row) in found:
            engine.add("autocentrum")
        if source != "ultimatespecs" and id(row) in us_found:
            engine.add("ultimatespecs")
        if source == "autocentrum" and _twin(row, by_gen[(row["Марка"], row["Модель"], row["Поколение"])]["ultimatespecs"]):
            engine.add("ultimatespecs")
        adac = adac_rows.get(id(row), {})
        if source != "adac" and adac.get("twins"):
            engine.add("adac")
            twin = adac["twins"][0]
            row[ADAC_COLUMN] = f"{twin[0]} · {twin[1]} · {twin[2]} kW · {twin[4]}–{twin[5] or ''}"
        # The engine's own first year at ADAC, for tools/version_years.py (not a column: it pops it).
        row["_adac_first"] = adac.get("first")
        # The other databases' first years of the same engine (autocentrum, ultimatespecs), for the same.
        row["_other_first"] = sorted(other_firsts.get(id(row), []))
        if id(row) in eea:
            engine.add("EEA")
        row["Подтверждение: мотор"] = _status(engine)
        key = (row["Марка"], row["Модель"], row["Поколение"])
        start, end = autocentrum.our_years(row["Годы (проверено)"])
        gen_known = key in ac_gens or key in adac_gens or key in us_gens or \
            any(by_gen[key][s] for s in ("autocentrum", "adac"))
        model_known = (row["Марка"], row["Модель"]) in known_models
        # A generation of a model they know that neither has (Genesis G80 DH), or one our table already calls
        # "вне ЕС" (Toyota Camry XV40 / XV50). Before 2011 the sources' cut-offs (autocentrum from 2010, ADAC
        # versions on sale in 2009) say nothing.
        # Only whole generations: ADAC and autocentrum both miss single special versions sold here (Golf GTI
        # Clubsport 2024, RS3 Performance Edition) — a version missing there stays "одна база". A generation
        # started from 2023 may simply not be in the sources yet (Scénic V E-Tech, GLC EQ).
        gen_from = gens.get((row["Марка"], row["Модель"]), {}).get(row["Поколение"], {}).get("from") or 0
        missing_gen = not gen_known and model_known and (end or 2026) >= 2011 and gen_from < 2023
        if ((engine == {"ultimatespecs"} and missing_gen) or "вне ЕС" in row["Поколение"]) and id(row) not in eea:
            row[MARKET_COLUMN] = NOT_HERE
        their = options.get(id(row), set()) if source != "autocentrum" else set()
        for column, field, codes, index in (("Подтверждение: коробка", "Коробка", autocentrum.OUR_GEARBOX, 0),
                                            ("Подтверждение: привод", "Привод", autocentrum.OUR_DRIVE, 1)):
            value, origin = row[field], row[f"{field}: откуда"]
            if not value:
                row[column] = "нет"
                continue

            def stated_by(value, origin):
                stated = set()
                if origin in STATED:
                    stated.add(STATED[origin] or source)
                if codes.get(value) and any(option[index] == codes[value] for option in their):
                    stated.add("autocentrum")
                if source != "ultimatespecs" and codes.get(value) and \
                        any(option[index] == codes[value] for option in us_options.get(id(row), set())):
                    stated.add("ultimatespecs")
                if source != "adac" and codes.get(value) in adac.get("gearbox" if index == 0 else "drive", set()):
                    stated.add("adac")
                # Stage 36: ADAC has the generation with one drive only (Clio, Polo: every version page read says
                # front, no version named all-wheel) — the row's drive is ADAC's too.
                if index == 1 and codes.get(value) and one_drive.get((row["Марка"], row["Модель"], row["Поколение"])) == codes[value]:
                    stated.add("adac")
                # EPA only when all its US versions say one value, ours (the US sells fewer variants: an A3 1.8
                # TFSI there is automatic only, so another value of EPA is no contradiction).
                if codes.get(value) and epa.get(id(row), (set(), set()))[index] == {codes[value]}:
                    stated.add("EPA")
                # France's register (2026-12-07): every French version of the engine has this gearbox; all-wheel drive
                # only where every description names it (front or rear it does not tell).
                # The UK's VCA (2026-12-07): the same rules, its own register.
                for register_name, register in (("ADEME", ademe), ("VCA", vca)):
                    said = register.get(id(row), (set(), set()))[index]
                    if codes.get(value) and (said == {codes[value]} if index == 0 else codes[value] == "4" and said == {"4"}):
                        stated.add(register_name)
                    # Front drive: the descriptions name no all-wheel drive and no version of the generation in our
                    # table drives the rear wheels (a front-drive platform: «not all-wheel» can only be front).
                    # Not where another source knows all-wheel drive for this engine (ADAC page, autocentrum,
                    # ultimatespecs).
                    # «2*»: the register's descriptions of the model never name all-wheel drive — front only where
                    # our table has no all-wheel version of the model either (Polo, Clio: never all-wheel).
                    if index == 1 and said == {"2*"} and (row["Марка"], row["Модель"]) not in awd_models:
                        said = {"2"}
                    if index == 1 and codes.get(value) == "f" and said == {"2"} and \
                            (row["Марка"], row["Модель"], row["Поколение"]) not in rear_generations and \
                            "4" not in (adac.get("page_drive") or set()) and \
                            not any(option[1] == "4" for option in their | us_options.get(id(row), set())):
                        stated.add(register_name)
                # 2026-12-26: five or more Dutch cars of the engine, nearly all with this drive (driven axles).
                if index == 1 and codes.get(value) and rdw_drive.get(id(row)) == codes[value]:
                    stated.add("RDW")
                # Stage 37: five or more listings the platform read with this engine and this gearbox.
                if index == 0 and codes.get(value) and listed.get(id(row), {}).get(codes[value], 0) >= LISTINGS_ENOUGH:
                    stated.add("объявления")
                # 2026-12-08: the drive the listings name (platform tools/portals/listing-gearboxes.php, «drive»): five
                # or more with ours and none with another.
                seen_drives = {k[6:]: n for k, n in listed.get(id(row), {}).items() if k.startswith("drive_") and n}
                if index == 1 and codes.get(value) and seen_drives.get(codes[value], 0) >= LISTINGS_ENOUGH and \
                        set(seen_drives) == {codes[value]}:
                    stated.add("объявления")
                return stated
            stated = stated_by(value, origin)
            page = adac.get("page_gearbox" if index == 0 else "page_drive")
            # ADAC's corrections are decided without EPA: a US-only variant must not keep a European error.
            if source != "adac" and page and codes.get(value) not in page and len(stated - {"EPA"}) < 2:
                said = "коробка" if index == 0 else "привод"
                # Every ADAC version of the engine read and none like ours — likely our error; else one of several.
                total, read = adac.get("pages_all", 0), adac.get("pages_read", 0)
                if not stated - {"EPA"} and len(page) == 1 and read >= total:
                    # Ours only worked out, every ADAC version says one other value: ADAC's (owner 2026-10-29).
                    value, origin = CODE_WORDS[next(iter(page))], FROM_ADAC
                    row[FIXED_COLUMN] = "; ".join(filter(None, [
                        row[FIXED_COLUMN], f"{said}: было {row[field]} ({row[f'{field}: откуда']}), у ADAC все {total} "
                                           f"версий — {value} ({adac['page_text']})"]))
                    row[field], row[f"{field}: откуда"] = value, origin
                    stated = stated_by(value, origin)
                else:
                    scope = f"все {total} версий" if read >= total else f"прочитано {read} из {total} версий"
                    says = " / ".join(CODE_WORDS[code] for code in sorted(page))
                    row[DIFF_COLUMN] = "; ".join(filter(None, [
                        row[DIFF_COLUMN], f"{said} — у ADAC {says} ({scope}; {adac['page_text']})"]))
            row[NO_EPA + column] = _status(stated - {"EPA"}) if stated - {"EPA"} else "нет"
            if stated:
                row[column] = _status(stated)
            elif origin in RULES:
                row[column] = "правило: " + RULES[origin]
            else:
                row[column] = "вывод: " + (origin or "без пометки")
    _odd_values(rows)
    FACELIFT_DOUBTS[:] = sorted(set(facelift_doubts))
    for row in rows:
        for column in ("Подтверждение: коробка", "Подтверждение: привод"):
            row.pop(NO_EPA + column, None)
    counts = {column: collections.Counter(row[column].split(":")[0].split(" (")[0] for row in rows) for column in COLUMNS}
    return counts


ADAC_DRIVE = {"Vorderrad": "f", "Hinterrad": "r", "Allrad": "4"}
TWO_WHEEL = re.compile(r"\b(2wd|4x2|sdrive|fwd|rwd|frontantrieb|heckantrieb)\b", re.I)


def _adac_one_drive(adac_gens):
    """{(brand, label, code): "f" | "r" | "4"} — generations whose ADAC pages give one drive: at least 3 version pages
    read and a third of the versions, every one the same drive, and no version named for the other (an all-wheel word
    on a front / rear page, a two-wheel word on an all-wheel one). Stage 36 (plan of stages 33–40)."""
    names = collections.defaultdict(set)
    for pages in _load("adac-versions.json").get("models", {}).values():
        for page in pages:
            names[page["page"]].update(v[0] for v in page["versions"])
    details = _load("adac-details.json").get("versions", {})
    out = {}
    for key, gen in adac_gens.items():
        every = {(page, name) for page in gen["pages"] for name in names.get(page, ())}
        drives = [ADAC_DRIVE.get(details[f"{page}|{name}"].get("drive")) for page, name in every
                  if f"{page}|{name}" in details]
        drives = [d for d in drives if d]
        if len(drives) < 3 or len(drives) * 3 < len(every) or len(set(drives)) != 1:
            continue
        drive = drives[0]
        word = TWO_WHEEL if drive == "4" else adac_check.AWD
        if any(word.search(name) for _page, name in every):
            continue
        out[key] = drive
    return out


LISTINGS_ENOUGH = 5
PHASE_CODES = {"дорестайлинг": "pre", "рестайлинг": "fl", "рестайлинг 2": "fl2", "обновление": "upd", "весь выпуск": "all"}
FUEL_CODES = {"бензин": "petrol", "газ (CNG)": "petrol", "газ (LPG)": "petrol", "бензин/E85 (Flexible Fuel)": "petrol",
              "дизель": "diesel", "гибрид": "hybrid_petrol", "гибрид (дизель)": "hybrid_diesel",
              "плагин-гибрид": "plugin", "электро": "electric"}


def _listing_gearboxes(rows):
    """{id(row): {"a": n, "m": n}} — listings the platform read, by the engine of the catalog they belong to
    (data/model-listings.json, platform tools/portals/listing-gearboxes.php: one engine of that fuel and power in
    the listing's year, its own gearbox not used to pick it). Stage 37 (plan of stages 33–40, owner 2026-11-13)."""
    # The catalog's model names (tools/build-model-specs.py label_to_model): "BMW 5" is our "Seria 5".
    catalog_model = {(m["brand"], m["label"]): m["model"] for m in _load("model-generations.json").get("models", [])}
    for name in ("autocentrum-models.json", "ultimatespecs-primary.json", "adac-primary.json"):
        for m in _load(name).get("models", []):
            if m.get("primary"):
                catalog_model.setdefault((m["brand"], m["label"]), m["mobile"])
    engines = collections.defaultdict(list)
    for engine in _load("model-listings.json").get("engines", []):
        engines[(engine["make"], engine["model"], engine["generation"], engine["phase"], engine["fuel"])].append(engine)
    out = {}
    for row in rows:
        # As tools/build-model-specs.py: "рестайлинг (2015)" (one body's facelift) is "all".
        key = (row["Марка"], catalog_model.get((row["Марка"], row["Модель"])), row["Поколение"], PHASE_CODES.get(row["Этап"], "all"),
               FUEL_CODES.get(row["Топливо"], ""))
        for engine in engines.get(key, []):
            if abs(engine["ccm"] - int(row["Объём, см³"] or 0)) <= 60 and abs(engine["hp"] - int(row["Мощность, л.с."] or 0)) <= 3:
                out[id(row)] = {"a": engine["a"], "m": engine["m"], **{f"drive_{k}": v for k, v in engine.get("drive", {}).items()}}
    return out


def _confirmed_without(status, ignored):
    """«подтверждено: ADEME + autocentrum» without ADEME — still two sources?"""
    if not status.startswith("подтверждено"):
        return False
    return len(set(status.split(": ", 1)[1].split(" + ")) - ignored) >= 2


def _odd_values(rows):
    """ADAC's gearbox / drive where ours is a lone, unconfirmed value of the generation (owner 2026-11-06)."""
    by_gen = collections.defaultdict(list)
    for row in rows:
        by_gen[(row["Марка"], row["Модель"], row["Поколение"])].append(row)
    changes = []
    for row in rows:
        if not row.get(DIFF_COLUMN) or row["Марка"] in ODD_KEEP_MAKES or \
                (row["Марка"], row["Поколение"], row["Версия"]) in ODD_KEEP:
            continue
        for part in DIFF_PARTS.split(row[DIFF_COLUMN]):
            found = DIFF_SCOPE.match(part)
            if not found or found.group(3) != "все":
                continue
            field = "Коробка" if found.group(1) == "коробка" else "Привод"
            column = "Подтверждение: " + found.group(1)
            if not row.get(NO_EPA + column, row[column]).startswith("одна база") or ODD_NAME[field].search(row["Версия"]):
                continue
            same = [o for o in by_gen[(row["Марка"], row["Модель"], row["Поколение"])]
                    if o is not row and o[field] == row[field]]
            # Another row's confirmation counts without the registers (ADEME: «not all-wheel» of other engines
            # must not keep a lone front drive that ADAC's every version of this engine calls all-wheel).
            if len(same) > ODD_ROWS or any(_confirmed_without(o.get(NO_EPA + column, o[column]), {"ADEME", "VCA"}) for o in same):
                continue
            # "полный / задний" (Isuzu D-Max, Ford S-Max): the base drive, all-wheel is a version of its own.
            says = [w for w in found.group(2).split(" / ") if w != "полный"] or ["полный"]
            if len(says) != 1:
                continue
            changes.append((row, field, column, part, says[0]))
    for row, field, column, part, value in changes:
        found = DIFF_SCOPE.match(part)
        page_text = part.split("версий; ", 1)[1].rsplit(")", 1)[0] if "версий; " in part else ""
        row[FIXED_COLUMN] = "; ".join(filter(None, [
            row[FIXED_COLUMN], f"{found.group(1)}: было {row[field]} ({row[f'{field}: откуда']}, одна база, в поколении "
                               f"больше нигде), у ADAC все {found.group(4)} версий — {value} ({page_text})"]))
        row[field], row[f"{field}: откуда"] = value, FROM_ADAC
        row[column] = _status({"adac"})
        row[DIFF_COLUMN] = "; ".join(p for p in DIFF_PARTS.split(row[DIFF_COLUMN]) if p != part)


def _registers_section(rows, share):
    """Stage 27: the EU's new-car register (EEA) and the US EPA — what they confirm and what to check by hand."""
    total = len(rows)
    eea_rows = sum("EEA" in row["Подтверждение: мотор"] for row in rows)
    epa_box = sum("EPA" in row["Подтверждение: коробка"] for row in rows)
    epa_drive = sum("EPA" in row["Подтверждение: привод"] for row in rows)
    eea = register_check._load("eea-registrations.json")
    years = eea.get("years", [])
    lines = ["", "## Официальные реестры (этап 27)", "",
             f"**EEA** — реестр ЕС новых легковых машин (CO2 monitoring, {min(years, default='')}–{max(years, default='')}): "
             "каждая машина, зарегистрированная новой в стране ЕС, с маркой, названием, топливом, см³ и кВт "
             "(`data/eea-registrations.json`, `tools/eea_import.py`; строка одной страны и одного года не берётся — "
             f"это ошибки ввода). Мотор версии есть в реестре в её годы (см³ ± 30, кВт ± 2): **{share(eea_rows, total)}** "
             "версий; такая версия продавалась в ЕС и с пометки «нет в Польше и Германии» снимается.",
             "",
             "**EPA** — реестр США (fueleconomy.gov, все версии с 2000 года): коробка и привод "
             "(`data/epa-vehicles.json`, `tools/epa_import.py`). Подтверждает, только когда все версии США той модели, "
             "объёма, топлива и лет говорят одно и то же — наше; другое значение США ошибкой не считается (в США "
             f"продают меньше вариантов: A3 1.8 TFSI там только автомат). Коробка: **{share(epa_box, total)}**, "
             f"привод: **{share(epa_drive, total)}** версий. На исправления по ADAC EPA не влияет.", ""]
    for name, register, text in (
            ("ADEME", register_check.ademe_options(rows),
             "реестр Франции (ADEME, выпуски 2010–2015 и нынешний рынок; Licence Ouverte / Etalab; "
             "`data/ademe-vehicles.json`, `tools/ademe_import.py`)"),
            ("VCA", register_check.vca_options(rows),
             "реестр Великобритании (VCA, выпуски 2000–2025; Open Government Licence; `data/vca-vehicles.json`, "
             "`tools/vca_import.py`; до 2019 года без мощности — мотор по см³)")):
        box = sum(name in row["Подтверждение: коробка"] for row in rows)
        drive = sum(name in row["Подтверждение: привод"] for row in rows)
        lines += [f"**{name}** — {text}: коробка подтверждается, когда все версии реестра той модели, топлива, кВт ± 2 и "
                  "объёма в годы версии называют одну коробку — нашу; полный привод — когда его называют все описания; "
                  "передний — когда описания модели где-то называют полный, а у этого мотора — нигде, и ни одна версия "
                  "поколения у нас не заднеприводная, и другие базы не знают у мотора полного. "
                  f"Коробка: **{share(box, total)}**, привод: **{share(drive, total)}** версий.", ""]
        doubt = collections.Counter()
        for row in rows:
            said = register.get(id(row), (set(), set()))[0]
            ours = autocentrum.OUR_GEARBOX.get(row["Коробка"])
            if len(said) == 1 and ours and ours not in said and not row["Подтверждение: коробка"].startswith("подтверждено"):
                doubt[(row["Марка"], row["Модель"], row["Поколение"], row["Коробка"])] += 1
        if doubt:
            lines += [f"Коробка: у нас один источник, а все версии {name} — другая (проверить): "
                      f"**{sum(doubt.values())}** версий; больше всего — " +
                      "; ".join(f"{b} {m} {g} ({ours}, {n})" for (b, m, g, ours), n in doubt.most_common(12)) + ".", ""]
    rdw = register_check.rdw_drives(rows)
    rdw_drive = sum("RDW" in row["Подтверждение: привод"] for row in rows)
    rdw_words = {v: k for k, v in autocentrum.OUR_DRIVE.items()}
    rdw_doubt = collections.Counter()
    for row in rows:
        said = rdw.get(id(row))
        if said and autocentrum.OUR_DRIVE.get(row["Привод"]) not in (None, said) and \
                not row["Подтверждение: привод"].startswith("подтверждено"):
            rdw_doubt[(row["Марка"], row["Модель"], row["Поколение"], row["Привод"], rdw_words[said])] += 1
    lines += ["**RDW** — реестр Нидерландов (opendata.rdw.nl, CC0; `data/rdw-drive.json`, `tools/rdw_drive_import.py`): "
              "какие оси ведущие, по выборке до 300 машин модели и объёма, только там, где привод был в одной базе. "
              f"Привод подтверждается, когда не меньше {register_check.RDW_ENOUGH} машин мотора (топливо, кВт ± 2, "
              "см³ ± 30, первая регистрация в годы версии) почти все (95 %) с нашим приводом. "
              f"Привод: **{share(rdw_drive, total)}** версий.", ""]
    if rdw_doubt:
        lines += ["Привод: у нас один источник, а машины RDW почти все с другим (проверить): "
                  f"**{sum(rdw_doubt.values())}** версий; больше всего — " +
                  "; ".join(f"{b} {m} {g} (у нас {ours}, RDW {says}, {n})" for (b, m, g, ours, says), n in
                            rdw_doubt.most_common(15)) + ".", ""]
    epa = register_check.epa_options(rows)
    gearbox_codes, drive_codes = autocentrum.OUR_GEARBOX, autocentrum.OUR_DRIVE
    doubt = collections.defaultdict(list)
    for row in rows:
        options = epa.get(id(row))
        if not options:
            continue
        for field, codes, index, column in (("Коробка", gearbox_codes, 0, "Подтверждение: коробка"),
                                            ("Привод", drive_codes, 1, "Подтверждение: привод")):
            said = options[index]
            if len(said) == 1 and codes.get(row[field]) and codes[row[field]] not in said and \
                    not row[column].startswith("подтверждено"):
                words = {v: k for k, v in codes.items() if k != "автомат (робот)"}
                doubt[(row["Марка"], row["Модель"], row["Поколение"], field.lower(), row[field],
                       words[next(iter(said))])].append(row)
    lines += ["### США говорят другое, а наше не подтверждено (проверить)", "",
              f"Наше значение — один источник или вывод, а все версии США того же мотора — другое: "
              f"**{sum(len(v) for v in doubt.values())}** версий. Часто это разница рынков, но бывает и наша ошибка "
              "(Audi RS3 «передний» — RS3 всегда полный).", "",
              "| Марка · модель · поколение | Что | У нас | В США | Версий | Например |", "|---|---|---|---|---:|---|"]
    for (brand, model, generation, what, ours, says), group in sorted(doubt.items(), key=lambda i: -len(i[1]))[:60]:
        lines.append(f"| {brand} {model} {generation} | {what} | {ours} | {says} | {len(group)} | "
                     f"{group[0]['Версия'][:40]} |")
    mild = register_check.eea_mild(rows)
    missed = collections.defaultdict(list)
    extra = collections.defaultdict(list)
    for row in rows:
        counts = mild.get(id(row))
        if not counts or "мягкий гибрид" in row.get("Ручная проверка", ""):
            continue  # checked by hand (data/model-engines-manual.json, stage 29)
        plain, hybrid = counts
        if not row["Мягкий гибрид с"] and hybrid >= 3 and plain < 3:
            missed[(row["Марка"], row["Модель"], row["Поколение"])].append(row)
        elif row["Мягкий гибрид с"] and plain >= 3 and hybrid < 3:
            extra[(row["Марка"], row["Модель"], row["Поколение"])].append(row)
    lines += ["", "### Мягкий гибрид по реестру ЕС (проверить)", "",
              "Реестр ЕС пишет гибриды отдельно (fuel mode H), мягкие тоже — чаще 48 В; 12-вольтовые страны часто пишут "
              "как обычный бензин / дизель. Сами не меняются: от этого зависит акциз.", "",
              f"Реестр — гибрид (в 3 странах и больше), у нас не мягкий гибрид: **{sum(len(v) for v in missed.values())}** "
              f"версий; у нас мягкий гибрид, реестр — обычный: **{sum(len(v) for v in extra.values())}** версий.", "",
              "| Что | Марка · модель · поколение | Версий | Например |", "|---|---|---:|---|"]
    for title, groups in (("реестр — гибрид, у нас нет", missed), ("у нас MHEV, реестр — обычный", extra)):
        for (brand, model, generation), group in sorted(groups.items(), key=lambda i: -len(i[1]))[:30]:
            lines.append(f"| {title} | {brand} {model} {generation} | {len(group)} | {group[0]['Версия'][:40]} |")
    lost = [item for item in eea.get("unmatched", []) if item[2] >= 10]
    lines += ["", "### В реестре ЕС, а у нас такой модели нет", "",
              f"Названия наших марок, зарегистрированные новыми в 10 странах и больше, которые не легли ни на одну "
              f"нашу модель: **{len(lost)}** (часть — версии под своим названием: GR Yaris, John Cooper Works, кемперы).", "",
              "| Марка | Название в реестре | Стран | Годы |", "|---|---|---:|---|"]
    for make, name, countries, first, last in lost[:80]:
        lines.append(f"| {make} | {name} | {countries} | {first}–{last} |")
    return lines


FACELIFT_DOUBTS = []  # (brand, model, generation, our facelift year or None, Wikipedia's) — filled by confirm()


def write_report(rows, today):
    """docs/MODEL-CONFIRMATION.md: the statuses by field, by source and by brand."""
    kinds = ["подтверждено", "одна база", "правило", "вывод", "нет", "нет данных о рестайлинге"]

    def kind(value):
        return next((k for k in kinds if value.startswith(k)), value.split(":")[0])

    def share(part, whole):
        return f"{part} ({part * 100 / whole:.0f} %)" if whole else "0"

    total = len(rows)
    lines = [
        "# Справочник моделей — насколько подтверждены данные",
        "",
        f"Сгенерировано `tools/confirm.py` ({today}) из `data/model-engines.csv`. Этап B61 п. 16 "
        "(`docs/PROJECT-MODELS.md`). **Подтверждено** — два независимых источника согласны (решение владельца "
        "23.10): autocentrum.pl, ultimatespecs.com, каталог ADAC, Википедия, реестр ЕС новых машин (EEA), реестр США (EPA). **Одна база** — значение есть только "
        "в одном источнике. **Правило** — электро и гибрид всегда с автоматом, модель только 4x4. **Вывод** — значение "
        "вычислено («механика, раз есть такая же с автоматом», «привод как у модели»). На странице пока ничего не меняется.",
        "",
        f"Версий в таблице: {total}.",
        "",
        "| Поле | Подтверждено | Одна база | Правило | Вывод | Нет |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for column in COLUMNS:
        counts = collections.Counter(kind(row[column]) for row in rows)
        none = counts["нет"] + counts["нет данных о рестайлинге"]
        lines.append(f"| {column.split(': ')[1]} | {share(counts['подтверждено'], total)} | "
                     f"{share(counts['одна база'], total)} | {share(counts['правило'], total)} | "
                     f"{share(counts['вывод'], total)} | {share(none, total)} |")
    phase = collections.Counter(row["Подтверждение: фаза"].split(": ", 1)[-1] if row["Подтверждение: фаза"].startswith(
        ("подтверждено", "одна база")) else row["Подтверждение: фаза"] for row in rows)
    lines += ["", "**Фаза (дорест / рест)** подробно — источники года рестайлинга или «без рестайлинга»:", "",
              "| Чем подтверждено | Версий |", "|---|---:|"]
    lines += [f"| {name} | {count} |" for name, count in phase.most_common()]
    adac_twins = sum(bool(row.get(ADAC_COLUMN)) for row in rows)
    not_here = [row for row in rows if row.get(MARKET_COLUMN) == NOT_HERE]
    lines += ["", "## Каталог ADAC (этап 17)", "",
              f"Версий, у которых в ADAC (рынок Германии, данные производителя) нашлась та же версия — тот же вид топлива, "
              f"мощность ± 3 л. с., объём ± 0,1 л, в продаже в те же годы: **{share(adac_twins, total)}**; пара — в колонке "
              f"«{ADAC_COLUMN}» (`data/model-engines.csv`). Страницы поколений — `data/adac-versions.json` "
              "(`tools/collect-adac-versions.py`).", "",
              "## Нет в Польше и Германии (этап 20)", "",
              f"Поколения только с ultimatespecs у моделей, которые autocentrum (Польша) или ADAC (Германия) знают, и "
              f"поколения «вне ЕС»: **{share(len(not_here), total)}** версий (колонка «{MARKET_COLUMN}»). Отдельную "
              "редкую версию, которой нет в обоих (Golf GTI Clubsport 2024, RS3 Performance Edition), так не помечаем — "
              "она «одна база». В таблице остаются; "
              "на странице и платформе их моторы не считаются существующими — уходят под черту обычным шрифтом "
              "(решение владельца 23.10).", "", "| Марка | Версий | Например |", "|---|---:|---|"]
    by_brand_not = collections.defaultdict(list)
    for row in not_here:
        by_brand_not[row["Марка"]].append(row)
    for brand, brand_rows in sorted(by_brand_not.items(), key=lambda item: -len(item[1]))[:25]:
        sample = "; ".join(dict.fromkeys(f"{r['Модель']} {r['Поколение']}: {r['Версия'][:40]}" for r in brand_rows[:40]))
        lines.append(f"| {brand} | {len(brand_rows)} | {sample[:160]} |")
    differ = [row for row in rows if row.get(DIFF_COLUMN)]
    # One line a generation and a disagreement; ours only inferred (by the name, a sibling version, a rule) first —
    # those are most likely our errors; one source against ADAC can be the market (ADAC is Germany's) or a version
    # ADAC does not list (Mégane III dCi 110 before the facelift: EDC only).
    groups = collections.defaultdict(lambda: {"rows": 0, "most": 0, "kind": "", "sample": ""})
    for row in differ:
        for match in DIFF_SCOPE.finditer(row[DIFF_COLUMN]):
            what, says, _scope, count = match.groups()
            ours = row["Коробка" if what == "коробка" else "Привод"]
            status = row["Подтверждение: коробка" if what == "коробка" else "Подтверждение: привод"]
            group = groups[(row["Марка"], row["Модель"], row["Поколение"], what, ours, says)]
            group["rows"] += 1
            group["most"] = max(group["most"], int(count))
            group["kind"] = group["kind"] or ("наше выведено" if kind(status) in ("вывод", "правило", "нет") else status)
            group["sample"] = group["sample"] or row["Версия"][:40]
    inferred = sum(g["rows"] for g in groups.values() if g["kind"] == "наше выведено")
    fixed = [row for row in rows if row.get(FIXED_COLUMN)]
    fixed_groups = collections.defaultdict(list)
    for row in fixed:
        for part in row[FIXED_COLUMN].split("; "):
            what, rest = part.split(": было ", 1)
            ours, says = rest.split(" (", 1)[0], rest.rsplit(" версий — ", 1)[1].split(" (", 1)[0]
            fixed_groups[(row["Марка"], row["Модель"], row["Поколение"], what, ours, says)].append(row)
    lines += ["", "## Исправлено по ADAC", "",
              f"Наше значение коробки или привода было только выведено (по названию, соседней версии, правилу), а все "
              f"версии ADAC с тем же мотором называют одно другое — ставится значение ADAC (решение владельца 29.10): "
              f"**{len(fixed)}** версий, прежнее значение — в колонке «{FIXED_COLUMN}», «откуда» — «{FROM_ADAC}». "
              "С 06.11 (решение владельца) — и там, где наше называет один источник, а в поколении такое значение больше "
              f"нигде не подтверждено (не больше {ODD_ROWS} версий, название его не говорит): Audi A1 «задний», BMW X5 E70 "
              "«механика». ADAC — рынок Германии.", "",
              "| Марка · модель · поколение | Что | Было | Стало | Версий | Например |", "|---|---|---|---|---:|---|"]
    for (brand, model, generation, what, ours, says), group_rows in sorted(fixed_groups.items(), key=lambda i: -len(i[1])):
        lines.append(f"| {brand} {model} {generation} | {what} | {ours} | {says} | {len(group_rows)} | "
                     f"{group_rows[0]['Версия'][:40]} |")
    lines += ["", "## ADAC говорит другое (проверить)", "",
              f"Коробка или привод версии не подтверждены вторым источником, а все прочитанные версии ADAC с тем же "
              f"мотором (страницы версий, `data/adac-details.json`) называют другое: **{share(len(differ), total)}** "
              f"версий, колонка «{DIFF_COLUMN}». Наше значение называет один источник — это бывает его ошибка, "
              "разница рынков (ADAC — Германия) или версия, которой ADAC не перечисляет; сами не меняются"
              + (f" (наше только выведено ещё у {inferred}: у ADAC не одно значение или прочитаны не все версии)"
                 if inferred else "") + ".", "",
              "| Марка · модель · поколение | Что | У нас | У ADAC | Версий ADAC | Наших версий | Откуда наше | Например |",
              "|---|---|---|---|---:|---:|---|---|"]
    order = sorted(groups.items(), key=lambda item: (item[1]["kind"] != "наше выведено", -item[1]["most"], -item[1]["rows"]))
    for (brand, model, generation, what, ours, says), group in order[:80]:
        lines.append(f"| {brand} {model} {generation} | {what} | {ours or '—'} | {says} | {group['most']} | {group['rows']} | "
                     f"{group['kind']} | {group['sample']} |")
    if len(order) > 80:
        lines.append(f"| … ещё {len(order) - 80} | | | | | | | |")
    lines += _registers_section(rows, share)
    if FACELIFT_DOUBTS:
        lines += ["", "## Рестайлинг: ручная проверка называет другой год (проверить)", "",
                  "Ручная проверка крупнейших поколений с одним источником (`data/model-facelifts-check.json`, 07.12: "
                  "Википедия, пресс-релиз производителя или автомобильная пресса, с цитатой): год в пределах года от "
                  "нашего — второй источник; иначе — здесь, значение не меняется.", "",
                  "| Марка · модель · поколение | У нас | Проверка (источник) |", "|---|---|---|"]
        fixed = {(r["Марка"], r["Модель"], r["Поколение"]) for r in rows if r.get("Подтверждение: фаза") == "ручная проверка"}
        for brand, model, generation, ours, says in FACELIFT_DOUBTS:
            if (brand, model, generation) in fixed:  # corrected by hand (data/model-engines-manual.json)
                continue
            lines.append(f"| {brand} {model} {generation} | {ours or 'без рестайлинга'} | {says} |")
    lines += ["", "## По источнику строки", "", "| Источник строки | Версий | Мотор подтверждён | Годы подтверждены |",
              "|---|---:|---:|---:|"]
    by_source = collections.defaultdict(list)
    for row in rows:
        by_source[row.get("Источник", "")].append(row)
    for source, source_rows in sorted(by_source.items(), key=lambda item: -len(item[1])):
        n = len(source_rows)
        lines.append(f"| {source} | {n} | {share(sum(kind(r['Подтверждение: мотор']) == 'подтверждено' for r in source_rows), n)} | "
                     f"{share(sum(kind(r['Подтверждение: годы']) == 'подтверждено' for r in source_rows), n)} |")
    lines += ["", "## По маркам", "",
              "Доля версий марки с подтверждённым значением (два источника).", "",
              "| Марка | Моделей | Версий | Мотор | Годы | Фаза | Коробка | Привод |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    by_brand = collections.defaultdict(list)
    for row in rows:
        by_brand[row["Марка"]].append(row)
    for brand, brand_rows in sorted(by_brand.items(), key=lambda item: (-len(item[1]), item[0])):
        n = len(brand_rows)
        cells = [f"{sum(kind(r[c]) == 'подтверждено' for r in brand_rows) * 100 // n} %" for c in COLUMNS]
        models = len({r["Модель"] for r in brand_rows})
        lines.append(f"| {brand} | {models} | {n} | " + " | ".join(cells) + " |")
    with open(os.path.join(ROOT, "docs", "MODEL-CONFIRMATION.md"), "w", encoding="utf8") as handle:
        handle.write("\n".join(lines) + "\n")
