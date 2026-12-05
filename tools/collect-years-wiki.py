#!/usr/bin/env python3
"""Generation years from the infoboxes of Wikipedia — the third voice for "Подтверждение: годы" (B61 stage 34,
plan of stages 33–40 approved by the owner 2026-11-13).

A generation's first and last year come from autocentrum.pl, ultimatespecs.com and the ADAC catalog; where only one
of them states them (or they differ), the years stay "одна база". Wikipedia's car articles carry the production
years in their infobox: de "Infobox PKW-Modell" (von / bis, with months), en "Infobox automobile" (production),
pl "Auto infobox" (okres produkcji), fr "Infobox Automobile" (années de production). The articles are found as
for the trims (tools/collect-trims-wiki.py articles(): the model's names and the generation codes).

Only the infoboxes count, not headings with years ("Facelift (2019)" is no generation). The infobox of a generation:
its start within 2.5 years of ours and two years in common. Per language the closest such infobox; the languages
together give one voice (owner: Wikipedia is one source): the span the most languages agree on (±1 year, as
tools/confirm.py compares the databases), ties to the language order de, en, pl, fr. tools/confirm.py compares it
with the databases like any other source.

Targets: the models with a generation (end 2010 or later, brand of 100+ versions) whose years are not confirmed by
two sources; every generation of such a model gets its span (the article is read anyway).

    python3 tools/collect-years-wiki.py                  # writes data/model-years-wiki.json
    python3 tools/collect-years-wiki.py "Mini|Paceman"   # prints, writes nothing
    python3 tools/collect-years-wiki.py --write "Ford|Transit"   # reads these models again into the file
Pages are cached in ~/.cache/autogood/wiki (tools/wiki_engines.py), one request in 2 seconds.
"""
import collections
import csv
import importlib.util
import json
import math
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
_spec = importlib.util.spec_from_file_location("trims", os.path.join(ROOT, "tools", "collect-trims-wiki.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)
import autocentrum  # noqa: E402
import wiki_engines  # noqa: E402

TABLE = os.path.join(ROOT, "data", "model-engines.csv")
OUT = os.path.join(ROOT, "data", "model-years-wiki.json")
LANGS = ("de", "en", "pl", "fr")
MAIN_BRAND_ROWS = 100
SINCE = 2010
STILL_MADE = 2100.0


FIELD = {"en": r"production", "pl": r"okres produkcji", "fr": r"ann[ée]es[^=\n]*"}
BOX = {"en": r"\{\{Infobox automobile", "pl": r"\{\{Auto infobox", "fr": r"\{\{Infobox Automobile"}
LIST_TEMPLATE = re.compile(r"\{\{\s*(?:ubl|unbulleted list|plainlist|plain list|flatlist|liste? horizontale)\s*\|?", re.I)
START_DATE = re.compile(r"\{\{\s*(?:start date(?: and age)?|date de début|data)\s*\|\s*(?:\d{1,2}\s*\|\s*)?((?:19|20)\d{2})[^{}]*\}\}", re.I)
NOW = re.compile(r"\s*\b(present|présent|obecnie|nadal|aujourd.hui|today|now)\b.*", re.I)


def _production(raw):
    """The production years of an infobox field: the first market that is not outside Europe ("2007–2014 (Brazil)"
    says nothing of the European car); a list ({{ubl|2012–2020 (Romania)|2014–2024 (Brazil)}}) item by item."""
    raw = START_DATE.sub(r"\1", raw)
    raw = LIST_TEMPLATE.sub("", raw)
    items = [item for item in re.split(r"\n\s*\*|\||<br\s*/?>|;", raw) if re.search(r"(19|20)\d{2}", item)]
    for item in items:
        market = " ".join(re.findall(r"\(([^)]*)\)", item))
        if market and T.OTHER_MARKET.search(market):
            continue
        value = NOW.sub("", T.clean(re.sub(r"\([^)]*\)", "", item)))
        span = T.years_in(value) if value else None
        if span and span[0] >= 1950:
            return span
    return None


def infoboxes(text, lang):
    """[(from, to)] of the article's generation infoboxes (fractional years as T.years_in gives them; to 2100 =
    still made). The nameplate's own infobox (en "Dacia Sandero": 2008–present over three generations) is no
    generation: an infobox whose span holds two others of the article is left out."""
    spans = []
    if lang == "de":
        for m in re.finditer(r"\{\{Infobox PKW-Modell(.*?)\n\}\}", text, re.S):
            body = m.group(1)
            von = re.search(r"\|\s*von\s*=\s*([^\n|]*)", body)
            bis = re.search(r"\|\s*bis\s*=\s*([^\n|]*)", body)
            first = T.years_in(T.clean(START_DATE.sub(r"\1", von.group(1)))) if von else None
            last = T.years_in(T.clean(START_DATE.sub(r"\1", bis.group(1)))) if bis and T.clean(bis.group(1)) else None
            if first:
                spans.append((first[0], last[1] if last else STILL_MADE))
    else:
        for m in re.finditer(BOX[lang] + r"(.*?)\n\}\}", text, re.S):
            field = re.search(r"\|\s*" + FIELD[lang] + r"\s*=\s*(.*?)(?=\n\s*\||\Z)", m.group(1), re.S)
            span = _production(field.group(1)) if field else None
            if span:
                spans.append(span)
    holds = lambda a, b: a is not b and a[0] <= b[0] + 0.5 and a[1] >= b[1] - 0.5
    return [a for a in spans if sum(holds(a, b) for b in spans) < 2]


def whole_years(span):
    """(2015.5, 2019.58) -> (2015, 2019); (2015, 2020.0) -> (2015, 2019); to 2100 -> None (still made)."""
    start, end = span
    return math.floor(start), (None if end >= STILL_MADE else math.floor(end - 1e-6))


def same(a, b):
    return abs(a[0] - b[0]) <= 1 and abs((a[1] or 2026) - (b[1] or 2026)) <= 1


def voice(per_lang):
    """One span for Wikipedia: the one most languages agree with (±1 year), ties to the order of LANGS."""
    if not per_lang:
        return None, []
    ranked = sorted(per_lang, key=lambda lang: (-sum(same(per_lang[lang], other) for other in per_lang.values()),
                                                LANGS.index(lang)))
    best = per_lang[ranked[0]]
    return best, [lang for lang in LANGS if lang in per_lang and same(per_lang[lang], best)]


def siblings(brand, model):
    """The brand's models of our table named like this one and longer ("Transit Courier", "Transit Connect" for
    "Transit"; "e-tron GT" for "e-tron"): their articles are not this model's."""
    return [other for b, other in MODELS if b == brand and other.lower() != model.lower()
            and other.lower().startswith(model.lower() + " ")]


def sibling_article(title, brand, model):
    """An article of another model of our table ("Ford Transit Courier" for the Transit); with or without the make
    ("Range Rover Sport (L494)")."""
    name = re.sub(r"\s*\(.*", "", title).lower()
    return any(name in (f"{brand} {other}".lower(), other.lower()) or name.startswith((f"{brand} {other} ".lower(), other.lower() + " "))
               for other in siblings(brand, model))


MODELS = set()


def generations():
    """{(brand, model): {code: (from, to)}} of the table, and the target models."""
    rows = list(csv.DictReader(open(TABLE, encoding="utf-8-sig"), delimiter=";"))
    gens = collections.defaultdict(dict)
    per_brand = collections.Counter()
    weak = set()
    for row in rows:
        start, end = autocentrum.our_years(str(row["Годы (проверено)"] or row["Годы (источник)"]))
        if not start:
            continue
        key = (row["Марка"], row["Модель"])
        MODELS.add(key)
        old = gens[key].get(row["Поколение"])
        gens[key][row["Поколение"]] = (min(start, old[0]), None if end is None or (old and old[1] is None)
                                       else max(end, old[1] if old else end)) if old else (start, end)
        if row.get("Рынок") or (end and end < SINCE):
            continue
        per_brand[row["Марка"]] += 1
        if not row["Подтверждение: годы"].startswith("подтверждено"):
            weak.add(key)
    main = {brand for brand, count in per_brand.items() if count >= MAIN_BRAND_ROWS}
    return gens, sorted(key for key in weak if key[0] in main)


def find(brand, names, lang, codes):
    """T.articles with fewer requests: a search only for the model's names (the generation codes are tried as titles,
    not searched), and the candidate articles fetched together (wiki_engines.prefetch)."""
    by_name = [f"{brand} {name}" for name in names]
    by_code = [title for code in codes for title in T.code_titles(brand, code)]
    hits = [hit for query in by_name for hit in T.search(query, lang)]
    wanted = by_name + by_code
    wiki_engines.prefetch([t for t in dict.fromkeys(wanted + hits) if any(T.title_starts(t, w) for w in wanted)][:60], lang)
    search = T.search
    T.search = lambda query, language, limit=10: search(query, language, limit) if query in by_name else []
    try:
        return T.articles(brand, names, lang, codes)
    finally:
        T.search = search


def model_years(brand, model, gens, langs=LANGS):
    names = T.model_names(brand, model)
    found = {lang: find(brand, names, lang, list(gens)) for lang in langs}
    if brand == "Land Rover" and model.startswith("Range Rover"):
        # Wikipedia names them without the make: "Range Rover (L405)", "Range Rover Sport (L494)".
        for lang in langs:
            seen = {title for title, _text in found[lang]}
            found[lang] += [item for item in find("Range", [model[len("Range "):]], lang, []) if item[0] not in seen]
    for lang in langs:
        found[lang] = [item for item in found[lang] if not sibling_article(item[0], brand, model)]
    out = {}
    for code, (g_from, g_to) in gens.items():
        per_lang, urls = {}, {}
        for lang, articles in found.items():
            best = None
            for title, text in articles:
                for span in infoboxes(text, lang):
                    if abs(span[0] - g_from) > 2.5 or T.overlap(g_from, (g_to or 2026) + 1, span[0], min(span[1], 2027)) < 2:
                        continue
                    if best is None or abs(span[0] - g_from) < abs(best[0][0] - g_from):
                        best = (span, title)
            if best:
                per_lang[lang] = whole_years(best[0])
                urls[lang] = f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(best[1].replace(' ', '_'))}"
        out[code] = (per_lang, urls)
    return out


def entry(per_lang, urls):
    span, agree = voice(per_lang)
    return {"span": list(span), "languages": {lang: list(value) for lang, value in per_lang.items()},
            "agree": agree, "sources": [urls[lang] for lang in agree if lang in urls]}


def main():
    """--langs de,en: only these languages (the others already read stay); the file is written after every model."""
    langs = LANGS
    for arg in sys.argv[1:]:
        if arg.startswith("--langs="):
            langs = tuple(lang for lang in arg.split("=", 1)[1].split(",") if lang in LANGS)
    only = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    write = not only or "--write" in sys.argv[1:]
    gens, targets = generations()
    if only:
        targets = [tuple(arg.split("|", 1)) for arg in only]
    old = {} if not write or not os.path.exists(OUT) else json.load(open(OUT, encoding="utf8")).get("generations", {})
    out = dict(old)
    # Reading a few models again keeps the count of the whole run.
    models = json.load(open(OUT, encoding="utf8")).get("models", len(targets)) if only and os.path.exists(OUT) else len(targets)
    for n, (brand, model) in enumerate(targets, 1):
        for code, (per_lang, urls) in model_years(brand, model, gens.get((brand, model), {}), langs).items():
            key = f"{brand}|{model}|{code}"
            before = old.get(key, {})
            # A model read again (--write): its languages of this run replace the old ones.
            merged = {lang: tuple(value) for lang, value in before.get("languages", {}).items() if lang not in langs}
            merged.update(per_lang)
            known = {url.split(".wikipedia")[0].rsplit("/", 1)[-1]: url for url in before.get("sources", [])}
            known.update(urls)
            if not merged:
                out.pop(key, None)
                continue
            out[key] = entry(merged, known)
            ours = gens[(brand, model)][code]
            print(f"{n}/{len(targets)} {key} ours {ours[0]}–{ours[1] or ''}: "
                  f"{out[key]['span'][0]}–{out[key]['span'][1] or ''} {out[key]['languages']}", flush=True)
        if write:
            with open(OUT, "w", encoding="utf8") as handle:
                json.dump({"note": "B61 stage 34: generation years from Wikipedia infoboxes (tools/collect-years-wiki.py)",
                           "models": models, "generations": out}, handle, ensure_ascii=False, indent=1,
                          sort_keys=True)
                handle.write("\n")
    print(f"DONE models={len(targets)} generations={len(out)}", flush=True)


if __name__ == "__main__":
    main()
