"""Plug-in hybrids autocentrum files as full hybrids (owner 2026-12-25, docs/MODEL-PLUGIN-FIX.md).

autocentrum keeps the engines of a "… Plug-In" body, and some plug-ins without the word, under "Hybrydowe". Taken as
they were, they became "гибрид" rows beside the plug-in rows of the other sources, and a car sold as "hybrid" got the
1.55 % excise instead of 0 %. apply() sets the engine type of the source itself before anything reads it, so the merge,
the confirmation and the mild-hybrid check all see a plug-in.

The opposite mistake too: a mild hybrid under "Hybrydowe plug-in" (Volvo S90 B5, B6) becomes petrol.

An engine is a plug-in when its body or its name says so (PLUGIN), or when it is in CHECKED: the name says nothing,
an independent source does. A diesel HYbrid4 (Peugeot, Citroen, DS) is a full hybrid; a mild "eHybrid 48V" is mild.
"""
import re

FULL = {"Hybrydowe": "Hybrydowe plug-in", "Hybrydowe Diesla": "Hybrydowe Diesla plug-in"}
PLUGIN = re.compile(
    r"plug[ _-]*in|\bphev\b|\btfsi ?e\b|\bp\d{3}e\b|\b4xe\b|\bt8\b|range extender|\br[ -]?ev\b|"
    r"\b[2-7]\d{2}x?l?e\b", re.I)
# "e-Hybrid" is a plug-in at the Volkswagen group only: Jeep's "e-Hybrid" is a 48 V one without a socket.
E_HYBRID = re.compile(r"\be[ -]?hybrid\b", re.I)
VW_GROUP = {"Audi", "Cupra", "Porsche", "Seat", "Skoda", "Volkswagen"}
MILD = re.compile(r"mild|mhev|48 ?v|\bmh\b|ehybrid 48", re.I)
# (brand, model, cc, hp): plug-ins the name does not give away -> the source that says so.
CHECKED = {
    ("BMW", "i8", 1499, 374): "ADAC i8 PlugIn-Hybrid 2018-05",
    ("BMW", "i8", 1499, 362): "ADAC i8 Coupe 2014-06, реестры ЕС и Великобритании",
    ("Chrysler", "Pacifica", 3605, 264): "реестр ЕС: Pacifica 3605 см³ plug-in",
    ("DS", "DS4", 1598, 225): "ADAC DS 4 E-Tense 225 PlugIn-Hybrid",
    ("DS", "DS7 (Crossback)", 1598, 300): "ADAC DS 7 E-Tense 300 PlugIn-Hybrid",
    ("Mercedes-Benz", "Klasa S", 2996, 476): "ADAC S 560 e PlugIn-Hybrid",
    ("OMODA", "9", 1499, 537): "ADAC OMODA 9 1.5 TGDI PHEV",
    ("Opel", "Grandland", 1598, 224): "ADAC Grandland X Hybrid 2020-01",
    ("Opel", "Grandland", 1598, 300): "ADAC Grandland X Hybrid4 2020-01",
    ("Porsche", "Panamera", 2995, 416): "реестры Франции и Великобритании: Panamera S E-Hybrid plug-in 2014–2016",
    # ultimatespecs, under "Petrol Engines" (is_checked() below).
    ("Peugeot", "308", 1598, 180): "ADAC 308 Plug-In Hybrid 180",
    ("Peugeot", "3008", 1598, 225): "ADAC 3008 HYBRID 225 2020-02",
}
# Full hybrids autocentrum keeps in a "… Plug-In" body.
NOT_PLUGIN = {
    ("Ford", "Kuga", 190): "ADAC Kuga 2.5 Hybrid 140 kW: Voll-Hybrid; the plug-in has 225 / 243",
}


def is_checked(brand, label, cc, hp):
    return (brand, label, int(cc or 0), int(hp or 0)) in CHECKED


def _cc(engine):
    digits = re.sub(r"\D", "", engine.get("Pojemność skokowa", ""))
    return int(digits or 0)


def apply(ac):
    """Corrects the engine types in place. Returns the number of engines changed."""
    changed = 0
    for model in ac["models"]:
        for gen in model["generations"]:
            for body in gen["bodies"]:
                for engine in body.get("engines", []):
                    name = f"{engine.get('name', '')} {engine.get('text', '')}"
                    # The other way round: Volvo S90 "B5 Benzynowy Mild Hybrid" filed under "Hybrydowe plug-in".
                    if engine["type"] == "Hybrydowe plug-in" and MILD.search(name) and not PLUGIN.search(name):
                        engine["type"] = "Benzynowe"
                        changed += 1
                    if engine["type"] not in FULL:
                        continue
                    if (model["brand"], model["label"], engine.get("hp")) in NOT_PLUGIN:
                        continue
                    words = f"{body['name']} {body.get('path', '')} {name}"
                    said = (PLUGIN.search(words) or model["brand"] in VW_GROUP and E_HYBRID.search(words)) \
                        and not MILD.search(name)
                    if said or is_checked(model["brand"], model["label"], _cc(engine), engine.get("hp")):
                        engine["type"] = FULL[engine["type"]]
                        changed += 1
    return changed


# Sold both as a full hybrid and as a plug-in with the same engine power (ADAC names both).
BOTH = {("Honda", "CR-V"), ("Hyundai", "Ioniq"), ("Kia", "Niro"), ("Toyota", "Prius")}


def twins(rows):
    """Full-hybrid rows that have a plug-in twin (same model, generation and size, power within 3 hp) and are not in
    BOTH: the mistake this module is about has come back. The builder prints them as problems."""
    def key(row):
        return row["Марка"], row["Модель"], row["Поколение"], str(row["Объём, см³"])

    plugins = {}
    for row in rows:
        if row["Топливо"] == "плагин-гибрид" and row["Мощность, л.с."]:
            plugins.setdefault(key(row), set()).add(int(row["Мощность, л.с."]))
    found = set()
    for row in rows:
        if row["Топливо"] not in ("гибрид", "гибрид (дизель)") or not row["Мощность, л.с."] or key(row)[:2] in BOTH:
            continue
        hp = int(row["Мощность, л.с."])
        if any(abs(hp - other) <= 3 for other in plugins.get(key(row), ())):
            found.add(f"{' '.join(key(row)[:3])} {key(row)[3]} см³ {hp} л. с.: и полный гибрид, и plug-in — проверить")
    return sorted(found)
