#!/usr/bin/env python3
"""Polish price lists of the makers — the Polish trim names (B61 stage 39, owner 2026-12-07).

A Polish price list («cennik», «specyfikacja») names the equipment lines a model was sold with in Poland, as the
columns of its price table: «Nadwozie Sedan   Active   Comfort   Style   GR SPORT   Executive». The maker's own
document is a source independent of Wikipedia and ADAC, and it is the Polish market.

Where the lists are: a maker keeps them on one host (Toyota — pdf.sites.toyota.pl). The Internet Archive's index
(CDX) of that host lists every PDF it ever saved with its date — one request; the PDF itself is read from the
archive copy («…/web/<date>id_/<url>»), one file every 3 s, cached in ~/.cache/autogood/pricelists. Only the
names of the columns go to the data — no prices, nothing else from the document.

    uv run --with pypdf --with cryptography python3 tools/collect-trims-pricelists.py [--brand Toyota] [--brand Hyundai]
        -> data/model-trims-pricelists.json

Columns: a line of the text with two or more names known as trims (our table, ADAC, the VIN Check price lists of
any brand) is a header; all the known names on it are the model's lines that year. A list goes to the year in its
file name («_2022», «my24», «rm26»), else to the year the archive saved it.
"""
import argparse
import collections
import glob
import json
import os
import re
import subprocess
import time
import unicodedata
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "model-trims-pricelists.json")
CACHE = os.path.expanduser("~/.cache/autogood/pricelists")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128 Safari/537.36"
DELAY = 3.0
_last = [0.0]

# Per maker: the host of its Polish PDFs, which file names are price lists, and file name -> our model
# (first match wins, so the longer names go first).
MAKERS = {
    # 2026-12-08: Jaguar Poland (jaguar.pl, «Cennik-Jaguar-F-Pace-MY23», 2015–2024) and Subaru Germany (subaru.de,
    # «Preise · Technische Daten · Ausstattung» and the model brochures, 2018–2026; ADAC names the German lines).
    "Jaguar": {
        "host": "jaguar.pl", "packages": True, "since": 2015,
        "list": r"cennik|(?:xe|xf|xj|f-type)_1\dmy",
        "skip": r"akcesori|serwis|gwaranc(?!ja\.pdf)|ubezpiecz",
        "models": [(r"e[-_ ]?pace", "E-Pace"), (r"f[-_ ]?pace", "F-Pace"), (r"i[-_ ]?pace", "I-Pace"), (r"f[-_ ]?type", "F-Type"),
                   (r"(?<![a-z])xe(?![a-z])", "XE"), (r"(?<![a-z])xf(?![a-z])", "XF"), (r"(?<![a-z])xj(?![a-z])", "XJ")],
    },
    "Subaru": {
        "host": "subaru.de", "market": "DE", "packages": True, "since": 2015, "name_first": True,
        "list": r"preis|pta|_dede_|modellprospekt",
        "skip": r"zubeh|archiv|ncap|flyer|aubi",
        "models": [(r"forester|(?<![a-z])for(?![a-z])", "Forester"), (r"crosstrek|(?<![a-z])ct(?![a-z])", "Crosstrek"),
                   (r"impreza|(?<![a-z])imp(?![a-z])", "Impreza"), (r"(?<![a-z])xv(?![a-z])", "XV"),
                   (r"outback|(?<![a-z])out(?![a-z])", "Outback"), (r"levorg|(?<![a-z])lev(?![a-z])", "Levorg"),
                   (r"brz", "BRZ"), (r"solterra|(?<![a-z])sol(?![a-z])", "Solterra"), (r"legacy", "Legacy"),
                   (r"uncharted", "UNCHARTED")],
    },
    # 2026-12-08: the German price lists of BMW (bmw.de, 2013–2026), named by the body code («Preisliste_G05»,
    # «F46_III») or the model («BMW_X1_Preisliste», «preisliste-bmwx2»). The code is kept with the list: a list
    # confirms only the generation of its code (the archive saved some lists years after they were made).
    "BMW": {
        "host": "bmw.de", "market": "DE", "since": 2013, "name_first": True, "packages": True,
        "code": r"(?<![A-Za-z0-9])([EFGUI]\d{2})(?!\d)",
        "list": r"preisliste",
        "skip": r"zubeh|leistungsverz|finan|bank|service|h.ndler|haendler|motorrad|rent|bps|brosch|preisangabe",
        "models": [(r"ix[-_ ]?1|U10_?BEV", "iX1"), (r"ix[-_ ]?2", "iX2"), (r"ix[-_ ]?3|(?<![a-z0-9])G08(?!\d)", "iX3"),
                   (r"(?<![a-z0-9])ix(?![a-z0-9])|(?<![a-z0-9])I20(?!\d)", "iX"), (r"(?<![a-z0-9])i3|I01", "i3"),
                   (r"(?<![a-z0-9])i8|I12|I15", "i8"), (r"(?<![a-z0-9])i4|G26_BEV", "i4"), (r"(?<![a-z0-9])i5", "i5"),
                   (r"(?<![a-z0-9])i7", "i7"), (r"xm|(?<![a-z0-9])G09(?!\d)", "XM"),
                   (r"x1|E84|F48|U11", "X1"), (r"x2|F39|U10", "X2"), (r"x3|F25|G01|G45|F97", "X3"),
                   (r"x4|F26|G02|F98", "X4"), (r"x5|F15|G05|F85|F95|G18", "X5"), (r"x6|F16|G06|F86|F96", "X6"),
                   (r"x7|G07", "X7"), (r"z4|E89|G29", "Z4"),
                   (r"(?<![a-z0-9])m8|8er|G14|G15|G16|F91|F92|F93", "8"), (r"(?<![a-z0-9])m6|6er|F06|F12|F13|G32", "6"),
                   (r"7er|F01|F02|G11|G12|G70", "7"), (r"(?<![a-z0-9])m5|5er|F10|F11|F07|G30|G31|G60|G61|G90|F90", "5"),
                   (r"(?<![a-z0-9])m4|4er|F32|F33|F36|F82|F83|G22|G23|G26|G82|G83", "4"),
                   (r"(?<![a-z0-9])m3|3er|F30|F31|F34|F80|G20|G21|G80|G81", "3"),
                   (r"(?<![a-z0-9])m2|2er|F22|F23|F44|F45|F46|F87|G42|G87|U06|F74", "2"),
                   (r"1er|F20|F21|F40|F70|E8[1278]", "1")],
    },
    # 2026-12-08: the German price lists of Mercedes-Benz (mercedes-benz.de, one «Preisliste» per model, 2012–2017,
    # dated «_160808» = 08.08.2016). The Polish catalogs name the engines only, not the lines (checked 2016, 2021).
    # ADAC is the German market too: its lines («Urban», «Style», «AVANTGARDE») are the ones these lists name.
    "Mercedes-Benz": {
        "host": "mercedes-benz.de", "market": "DE", "since": 2012, "yymmdd": True, "packages": True, "name_first": True,
        "list": r"preisliste|preisblatt",
        "skip": r"flotten|grosskunden|kids|zubeh|collection|accessor|start[-_]paket|lifestyle|service",
        "models": [(r"amg[-_ ]?gt", "AMG GT"), (r"(?<![a-z])sls(?![a-z])", "SLS AMG"),
                   *[(rf"(?<![a-z]){m.lower()}(?![a-z])", m) for m in ("CLA", "CLS", "CLK", "CLC", "GLA", "GLB", "GLC", "GLE",
                                                                       "GLK", "GLS", "SLK", "SLC", "EQA", "EQB", "EQC",
                                                                       "EQE", "EQS", "EQV", "EQT")],
                   (r"(?<![a-z])ml(?![a-z])|(?<![a-z])m[-_]klasse", "ML"), (r"viano", "Viano"), (r"vito", "Vito"),
                   (r"sprinter", "Sprinter"), (r"citan", "Citan"),
                   *[(rf"(?<![a-z]){m.lower()}[-_ ]?(?:klasse|class)", m) for m in ("CL", "GL", "SL", "R", "G", "V", "X",
                                                                                    "A", "B", "C", "E", "S")]],
    },
    "Toyota": {
        "host": "pdf.sites.toyota.pl",
        "list": r"(?:^|[/_])spec[-_]",
        "skip": r"_en\b|gielda|regulamin|specjal|business|_bev_|electric|_ev[_.]",
        "models": [
            (r"corolla[-_]cross", "Corolla Cross"), (r"yaris[-_]cross", "Yaris Cross"), (r"gr[-_]?yaris", None),
            (r"proace[-_]city", "Proace City"), (r"proace[-_]max", "Proace Max"), (r"proace", "Proace (Verso)"),
            (r"c[-_]?hr", "C-HR"), (r"rav4", "RAV 4"), (r"corolla", "Corolla"), (r"auris", "Auris"),
            (r"aygo", "Aygo (X)"), (r"yaris", "Yaris"), (r"camry", "Camry"), (r"prius[-_]plus", None),
            (r"prius", "Prius"), (r"highlander", "Highlander"), (r"lc150|lc_|lc\.|land[-_]cruiser|lcv8", "Land Cruiser"),
            (r"hilux", "Hilux"), (r"avensis", "Avensis"), (r"verso", "Verso"), (r"gt86", "GT86"), (r"gr86", "GR86"),
            (r"supra", "Supra"), (r"mirai", "Mirai"), (r"bz4x", "bZ4X"),
        ],
    },
    "Hyundai": {
        "host": "hyundai.pl",
        "list": r"cennik",
        "skip": r"akcesori|serwis|gwaranc|ubezpiecz|czesci|opon|flot",
        "models": [
            (r"grand[-_ ]?santa[-_ ]?fe", "Grand Santa Fe"), (r"santa[-_ ]?fe", "SANTA FE"), (r"tucson", "TUCSON"),
            (r"ix35", "ix35"), (r"ix20", "ix20"), (r"i10", "i10"), (r"i20", "i20"), (r"i30", "i30"), (r"i40", "i40"),
            (r"kona", "KONA"), (r"elantra", "Elantra"), (r"ioniq[-_ ]?5", "IONIQ 5"), (r"ioniq[-_ ]?6", "IONIQ 6"),
            (r"ioniq", "IONIQ"), (r"bayon", "BAYON"), (r"h350", "H350"), (r"h[-_]?1(?!\d)", "H-1"),
            (r"veloster", "Veloster"), (r"genesis", "Genesis"), (r"nexo", "NEXO"), (r"staria", "STARIA"),
        ],
    },
    "Skoda": {
        "host": "skoda-auto.pl",
        "list": r"cennik",
        "skip": r"promo|felg|lpg|akcesori|serwis|gwaranc|flot|ubezpiecz",
        "models": [(r"octavia", "Octavia"), (r"superb", "Superb"), (r"fabia", "Fabia"), (r"kodiaq", "Kodiaq"),
                   (r"karoq", "Karoq"), (r"kamiq", "Kamiq"), (r"scala", "Scala"), (r"citigo", "Citigo"), (r"rapid", "Rapid"),
                   (r"yeti", "Yeti"), (r"roomster|praktik", "Roomster"), (r"enyaq", "Enyaq"), (r"elroq", "Elroq")],
    },
    "Volkswagen": {
        "host": "volkswagen.pl",
        "list": r"cennik",
        "skip": r"sportsvan|akcesori|serwis|gwaranc|flot|ubezpiecz|uzytkow",
        "models": [(r"t-?roc", "T-Roc"), (r"t-?cross", "T-Cross"), (r"golf", "Golf"), (r"passat", "Passat"), (r"polo", "Polo"),
                   (r"tiguan", "Tiguan"), (r"touran", "Touran"), (r"sharan", "Sharan"), (r"arteon", "Arteon"),
                   (r"touareg", "Touareg"), (r"(?<![a-z])up(?![a-z])", "up!"), (r"id\.?3", "ID.3"), (r"id\.?4", "ID.4"),
                   (r"id\.?5", "ID.5"), (r"id\.?7", "ID.7"), (r"taigo", "Taigo"), (r"arteon", "Arteon")],
    },
    "Opel": {
        "host": "opel.pl",
        "list": r"cennik|pricelist",
        "skip": r"flexcare|ofc|akcesori|serwis|gwaranc|ubezpiecz|tech_specs",
        "models": [(r"astra", "Astra"), (r"corsa", "Corsa"), (r"insignia", "Insignia"), (r"mokka", "Mokka"),
                   (r"crossland", "Crossland (X)"), (r"grandland", "Grandland (X)"), (r"zafira[-_ ]?life", "Zafira Life"),
                   (r"zafira", "Zafira"), (r"combo", "Combo"), (r"vivaro", "Vivaro"), (r"movano", "Movano"),
                   (r"meriva", "Meriva"), (r"adam", "Adam"), (r"karl", "Karl"), (r"antara", "Antara"), (r"cascada", "Cascada"),
                   (r"agila", "Agila"), (r"ampera", "Ampera"), (r"frontera", "Frontera")],
    },
    "Ford": {
        "host": "ford.pl",
        "list": r"price-list|cennik",
        "skip": r"protect|promocj|outlet|akcesori|serwis|gwaranc|ubezpiecz",
        "models": [(r"mach[-_ ]?e", "Mustang Mach-E"), (r"mustang", "Mustang"), (r"tourneo[-_ ]?custom", "Tourneo Custom"),
                   (r"transit[-_ ]?custom", "Transit Custom"), (r"tourneo[-_ ]?courier", "Tourneo Courier"),
                   (r"transit[-_ ]?courier", "Transit Courier"), (r"tourneo[-_ ]?connect", "Tourneo Connect"),
                   (r"transit[-_ ]?connect", "Transit Connect"), (r"transit", "Transit"), (r"ecosport", "EcoSport"),
                   (r"s[-_ ]?max", "S-Max"), (r"c[-_ ]?max", "C-Max"), (r"b[-_ ]?max", "B-Max"), (r"galaxy", "Galaxy"),
                   (r"kuga", "Kuga"), (r"focus", "Focus"), (r"fiesta", "Fiesta"), (r"mondeo", "Mondeo"), (r"puma", "Puma"),
                   (r"edge", "Edge"), (r"ranger", "Ranger"), (r"explorer", "Explorer"), (r"(?<![a-z])ka(?![a-z])", "Ka/Ka+")],
    },
    "Audi": {
        "host": "audi.pl",
        "list": r"cennik",
        "skip": r"exclusive|akcesori|serwis|gwaranc|ubezpiecz",
        # Audi «S6», «RS 6» — the sport models of the same line: one table with the A6.
        "models": [(r"q4", "Q4"), (r"q6", "Q6 e-tron"), (r"e-?tron[-_ %20]*gt", "e-tron GT"), (r"a6[-_ %20]*e-?tron", "A6 e-tron"),
                   (r"(?:rs[-_ %20]*|s|a)8(?!\d)", "A8"), (r"(?:rs[-_ %20]*|s|a)7(?!\d)", "A7"), (r"(?:rs[-_ %20]*|s|a)6(?!\d)", "A6"),
                   (r"(?:rs[-_ %20]*|s|a)5(?!\d)", "A5"), (r"(?:rs[-_ %20]*|s|a)4(?!\d)", "A4"), (r"(?:rs[-_ %20]*|s|a)3(?!\d)", "A3"),
                   (r"(?:s|a)1(?!\d)", "A1"), (r"(?:rs[-_ %20]*|s)?q8", "Q8"), (r"(?:s)?q7", "Q7"), (r"(?:rs[-_ %20]*|s)?q5", "Q5"),
                   (r"(?:rs[-_ %20]*)?q3", "Q3"), (r"(?:s)?q2", "Q2"), (r"(?<![a-z])tts?(?![a-z])", "TT"), (r"r8", "R8"),
                   (r"e-?tron", "e-tron")],
    },
    "Fiat": {
        "host": "fiat.pl",
        "list": r"cennik",
        "skip": r"podwozi|akcesori|serwis|gwaranc|ubezpiecz|tech[-_]specs",
        "models": [(r"500x", "500X"), (r"500l", "500L"), (r"500c?(?![0-9])", "500"), (r"tipo", "Tipo"), (r"panda", "Panda"),
                   (r"punto", "Punto"), (r"bravo", "Bravo"), (r"doblo", "Doblo"), (r"ducato", "Ducato"), (r"fiorino", "Fiorino"),
                   (r"qubo", "Qubo"), (r"freemont", "Freemont"), (r"fullback", "Fullback"), (r"talento", "Talento"),
                   (r"124", "124 Spider"), (r"(?<!\d)600(?!\d)", "600"), (r"scudo", "Scudo")],
    },
    "Mazda": {
        "host": "mazda.pl",
        "list": r"cennik|pricelist|pricing",
        "skip": r"akcesori|gwaranc|serwis|ubezpiecz|wyposa.enie[-_ %20]*dodatkowe",
        # «Cennik Mazda6 2015», «mazda3_cennik», «cx52015pricelist», «/brochures/mx-5/…», «mazda2_VI_31 03 09».
        "models": [(r"cx[-_ %20]*30", "CX-30"), (r"cx[-_ %20]*60", "CX-60"), (r"cx[-_ %20]*80", "CX-80"),
                   (r"cx[-_ %20]*3(?!0)", "CX-3"), (r"cx[-_ %20]*5(?!0)", "CX-5"), (r"cx[-_ %20]*7(?!\d)", "CX-7"),
                   (r"mx[-_ %20]*30", "MX-30"), (r"mx[-_ %20]*5", "MX-5"), (r"rx[-_ %20]*8", "RX-8"),
                   (r"mazda[-_ %20]*2[-_ %20]*hybrid", "2 Hybrid"), (r"mazda[-_ %20]*([2356])(?!\d)", None)],
    },
    "Citroen": {
        "host": "citroen.pl",
        "list": r"cennik",
        "skip": r"serwis|dobrego|akcesori|gwaranc|ubezpiecz|opon",
        "models": [(r"c5[-_ ]?aircross", "C5 Aircross"), (r"c3[-_ ]?aircross", "C3 Aircross"), (r"c4[-_ ]?aircross", "C4 Aircross"),
                   (r"c4[-_ ]?cactus", "C4 Cactus"), (r"grand[-_ ]?c4|c4[-_ ]?spacetourer", "Grand C4 Picasso / SpaceTourer"),
                   (r"c4[-_ ]?picasso", "C4 Picasso"), (r"c5[-_ ]?x(?![a-z])", "C5 X"), (r"c3[-_ ]?picasso", "C3 Picasso"),
                   (r"c-?elys", "C-Elysée"), (r"spacetourer", "SpaceTourer"), (r"berlingo", "Berlingo"), (r"jumper", "Jumper"),
                   (r"jumpy", "Jumpy"), (r"(?<![a-z0-9])c1(?!\d)", "C1"), (r"(?<![a-z0-9])c3(?!\d)", "C3"),
                   (r"(?<![a-z0-9])c4(?!\d)", "C4"), (r"(?<![a-z0-9])c5(?!\d)", "C5"), (r"(?<![a-z])ami(?![a-z])", "AMI")],
    },
    "Peugeot": {
        "host": "peugeot.pl",
        "list": r"cennik|price[-_]list",
        "skip": r"opon|serwis|akcesori|gwaranc|ubezpiecz|spec",
        "models": [(r"rifter", "Rifter"), (r"traveller", "Traveller"), (r"partner", "Partner"), (r"expert", "Expert"),
                   (r"boxer", "Boxer"), (r"rcz", "RCZ"), (r"bipper", "Bipper"),
                   *[(rf"(?<![0-9]){n}(?![0-9])", n) for n in ("2008", "3008", "5008", "4008", "108", "208", "308", "408", "508",
                                                                "301", "107", "207", "807")]],
    },
    "Nissan": {
        "host": "nissan.pl",
        "list": r"cennik|pricelist|prices",
        "skip": r"accessor|akcesori|motability|brossure/(?!prices)|serwis|gwaranc",
        "models": [(r"x-?trail", "X-Trail"), (r"qashqai", "Qashqai"), (r"juke", "Juke"), (r"micra", "Micra"), (r"leaf", "Leaf"),
                   (r"ariya", "Ariya"), (r"townstar", "Townstar"), (r"interstar", "Interstar"), (r"primastar", "Primastar"),
                   (r"navara", "Navara"), (r"nv200|evalia", "NV200"), (r"nv250", "NV250"), (r"nv300", "NV300"), (r"note", "Note"),
                   (r"pulsar", "Pulsar"), (r"370z", "370Z"), (r"gt-?r(?![a-z])", "GT-R"), (r"murano", "Murano")],
    },
    "Kia": {
        "host": "kia.pl",
        "list": r"cennik",
        "skip": r"akcesori|serwis|gwaranc|ubezpiecz|wzor",
        "models": [(r"xceed", "XCeed"), (r"pro[-_ ]?c?ee['_ ]?d|proceed", "pro cee'd / ProCeed"), (r"c?ee['_ ]?d(?![a-z])|ceed", "cee'd / Ceed"),
                   (r"sportage", "Sportage"), (r"sorento", "Sorento"), (r"picanto", "Picanto"), (r"(?<![a-z])rio", "Rio"),
                   (r"stonic", "Stonic"), (r"niro", "Niro"), (r"carens", "Carens"), (r"carnival", "Carnival"), (r"soul", "Soul"),
                   (r"optima", "Optima"), (r"venga", "Venga"), (r"stinger", "Stinger"), (r"ev6", "EV6"), (r"ev9", "EV9"),
                   (r"ev3", "EV3"), (r"magentis", "Magentis")],
    },
    "Mitsubishi": {
        "host": "mitsubishi.pl",
        "list": r"cennik",
        "skip": r"prezent|4work|akcesori|serwis|gwaranc|ubezpiecz",
        "models": [(r"eclipse", "Eclipse Cross"), (r"outlander", "Outlander"), (r"space[-_ %20]*star", "Space Star"),
                   (r"asx", "ASX"), (r"l200", "L200"), (r"lancer", "Lancer"), (r"pajero", "Pajero"), (r"colt", "Colt")],
    },
}


def key(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9+]+", " ", text).strip()


def fetch(url, name):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not (os.path.exists(path) and os.path.getsize(path) > 2000):
        wait = DELAY - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        subprocess.run(["curl", "-s", "-L", "--max-time", "120", "-A", UA, "-o", path, url], check=False)
        _last[0] = time.time()
    # A copy of exactly 1 MiB is the archive's cut (2026-12-08: it kept the first MiB of 256 lists) — not a list.
    if os.path.exists(path) and os.path.getsize(path) == 1048576:
        return None
    return path if os.path.exists(path) and open(path, "rb").read(5) == b"%PDF-" else None


SAVED_ONLY = False  # --saved: the lists read earlier (cdx-*.json, dom-*.txt), the archive not asked again


def archive_index(host):
    """Every PDF the archive saved on the maker's domain (www. and without, http and https)."""
    path = os.path.join(CACHE, f"cdx-{host}.json")
    if SAVED_ONLY and not os.path.exists(path):
        text = os.path.join(CACHE, f"dom-{host}.txt")
        return [tuple(line.split()[:2]) for line in open(text, encoding="utf8")
                if ".pdf" in line.lower() and len(line.split()) >= 2] if os.path.exists(text) else []
    url = (f"https://web.archive.org/cdx/search/cdx?url={host}&matchType=domain&output=json&fl=timestamp,original"
           "&filter=statuscode:200&filter=mimetype:application/pdf&collapse=urlkey&limit=30000")
    for attempt in range(4):
        if os.path.exists(path):
            try:
                rows = json.load(open(path, encoding="utf8"))
                return [(row[0], row[1]) for row in rows[1:] if ".pdf" in row[1].lower()]
            except ValueError:  # «Temporarily Offline», «504» — not kept, asked again a bit later
                os.remove(path)
                time.sleep(30 * attempt)
        subprocess.run(["curl", "-s", "--max-time", "180", "-A", UA, "-o", path, url], check=False)
    # The same list read earlier as text («timestamp url» per line), if the archive is still away.
    text = os.path.join(CACHE, f"dom-{host}.txt")
    if os.path.exists(text):
        return [tuple(line.split()[:2]) for line in open(text, encoding="utf8") if ".pdf" in line.lower() and len(line.split()) >= 2]
    print(f"{host}: архив не ответил", flush=True)
    return []


def year_of(name, stamp, yymmdd=False):
    """«spec_corolla_2022.pdf» -> 2022; «…_my24…», «…_rm26…» -> 2024 / 2026; else the archive's year."""
    found = re.search(r"(?<!\d)(20[012]\d)(?!\d)", name)
    if found:
        return int(found.group(1))
    if yymmdd:  # «Preisliste_A-Klasse_w176_2_160808.pdf» -> 2016
        found = re.search(r"(?<!\d)(1\d|2[0-6])(0[1-9]|1[0-2])([0-3]\d)(?!\d)", name)
        if found:
            return 2000 + int(found.group(1))
    found = re.search(r"(?:my|py|rm|rp|mc)[-_]?(\d{2})(?!\d)", name, re.I)
    if found:
        return 2000 + int(found.group(1))
    return int(stamp[:4]) if stamp else None


def pdf_text(path):
    import pypdf  # run with: uv run --with pypdf

    out = []
    try:
        for page in pypdf.PdfReader(path).pages:
            try:
                out.append(page.extract_text(extraction_mode="layout"))
            except Exception:  # a damaged page — the rest still reads
                continue
    except Exception:  # a damaged file (the archive saved part of it) — nothing to read
        return ""
    return "\n".join(out)


def vocabulary():
    """Every name known as a trim: our table, the ADAC catalog of every model, the VIN Check price lists."""
    names = set()
    for name in ("model-trims.json", "model-trims-adac-all.json"):
        path = os.path.join(ROOT, "data", name)
        if os.path.exists(path):
            for row in json.load(open(path, encoding="utf8"))["rows"]:
                names.update(row["trims"] + row["sport"])
    path = os.path.join(ROOT, "data", "model-trims-vin.json")
    if os.path.exists(path):
        for row in json.load(open(path, encoding="utf8"))["rows"]:
            names.update(row["columns"])
    names = {re.sub(r"\s*\(.*?\)", "", n).strip() for n in names}
    # Not a line on its own: one or two letters, numbers, words every price list repeats.
    stop = {"basis", "base", "plus", "edition", "pack", "sport", "line", "standard", "hybrid", "business"}
    return {n for n in names if len(key(n)) >= 3 and not re.fullmatch(r"[\d\s.]+", n) and key(n) not in stop}


def own_names():
    """{(brand, model): its own line names} — our table and the ADAC catalog; the stop words of vocabulary() out."""
    names = collections.defaultdict(set)
    for name in ("model-trims.json", "model-trims-adac-all.json"):
        path = os.path.join(ROOT, "data", name)
        if os.path.exists(path):
            for row in json.load(open(path, encoding="utf8"))["rows"]:
                names[(row["brand"], row["model"])].update(re.sub(r"\s*\(.*?\)", "", n).strip() for n in row["trims"] + row["sport"])
    stop = {"basis", "base", "plus", "edition", "pack", "sport", "line", "standard", "hybrid", "business", "speedshift"}
    return {k: sorted(n for n in v if len(key(n)) >= 4 and key(n) not in stop and not re.fullmatch(r"[\d\s.]+", n))
            for k, v in names.items()}


def columns(text, vocab):
    patterns = {name: re.compile(r"(?<![\w-])" + r"\s+".join(map(re.escape, name.split())) + r"(?![\w-])", re.I)
                for name in vocab}
    found = collections.Counter()
    spelled = {}
    for line in text.splitlines():
        here = {}
        for name, pattern in patterns.items():
            match = pattern.search(line)
            if match:
                here[key(name)] = (match.start(), match.group(0))
        # A longer name on the line swallows a shorter one inside it («GR SPORT» — not also «Sport»).
        keep = {k: v for k, v in here.items() if not any(k != o and f" {k} " in f" {o} " for o in here)}
        if len(keep) >= 2:
            for k, (_at, text_name) in keep.items():
                found[k] += 1
                spelled.setdefault(k, re.sub(r"\s+", " ", text_name))
    return [spelled[k] for k, _n in found.most_common()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--brand", action="append")
    parser.add_argument("--out", default=OUT, help="another file, to run two makers at once; merge after")
    parser.add_argument("--saved", action="store_true", help="use the archive lists read earlier, do not ask again")
    args = parser.parse_args()
    global SAVED_ONLY
    SAVED_ONLY = args.saved
    vocab = vocabulary()
    own = own_names()
    old = json.load(open(args.out, encoding="utf8"))["rows"] if os.path.exists(args.out) else []
    rows = [r for r in old if args.brand and r["brand"] not in args.brand]
    for brand, maker in MAKERS.items():
        if args.brand and brand not in args.brand:
            continue
        chosen = {}
        for stamp, original in sorted(archive_index(maker["host"])):
            raw = re.sub(r"[?#].*", "", original).rstrip("/").rsplit("/", 1)[-1]  # the cache file keeps this name
            name = urllib.parse.unquote(raw)
            where = urllib.parse.unquote(re.sub(r"^https?://[^/]+", "", original))  # the path: «/models/octavia/cenniki/…», «/cenniki-2019/…»
            if not re.search(maker["list"], where, re.I) or re.search(maker["skip"], where, re.I) or int(stamp[:4]) < maker.get("since", 2014):
                continue
            model = None
            # The German lists: the file name first («…/mercedes-amg-gt/…/Preisliste-S-Klasse…» is the S-Class).
            for place in ((name, where) if maker.get("name_first") else (where,)):
                for pattern, m in maker["models"]:
                    found_model = re.search(pattern, place, re.I)
                    if found_model:
                        # A pattern with a group and no name: the group is the model («mazda6» -> «6»).
                        model = m if m or not found_model.groups() else found_model.group(1)
                        break
                if model:
                    break
            if not model:
                continue
            year = year_of(name, "", maker.get("yymmdd")) or year_of(where, stamp)
            if maker.get("yymmdd") and year < maker["since"]:
                continue
            # One list per model and year: a «wyprzedaż» (clearance) one only when there is no other.
            rank = (0 if "wyprzeda" in name else 1, stamp)
            code = re.search(maker["code"], name) if maker.get("code") else None
            code = code.group(1).upper() if code else ""
            chosen.setdefault((model, year, code), []).append((rank, stamp, original, name, raw))
        for (model, year, code), candidates in sorted(chosen.items()):
            # The best candidate first; a cut or missing copy -> the next one of the same model, year and code.
            for _rank, stamp, original, name, raw in sorted(candidates, reverse=True)[:4]:
                path = fetch(f"https://web.archive.org/web/{stamp}id_/{original}", f"{brand.lower()}-{stamp}-{raw}")
                if path:
                    break
            if not path:
                print(f"{brand} {model} {year}: не скачан {original}", flush=True)
                continue
            text = pdf_text(path)
            found = columns(text, vocab)
            # A line of this very model that the list names twice or more (a package row «AMG Line», a heading
            # «Ausstattungslinie Urban»): the maker's own list of that model and year names it.
            packages = [n for n in own.get((brand, model), []) if key(n) not in {key(f) for f in found}
                        and len(re.findall(r"(?<![\w-])" + r"\s+".join(map(re.escape, n.split())) + r"(?![\w-])", text, re.I)) >= 2
                        ] if maker.get("packages") else []
            print(f"{brand} {model} {year}: {found[:8]} + {packages[:6]}  ({name})", flush=True)
            if found or packages:
                rows.append({"brand": brand, "model": model, "from": str(year), "to": str(year), "market": maker.get("market", "PL"),
                             "columns": found[:12], "packages": packages[:12], "file": name, **({"code": code} if code else {}),
                             "source": f"https://web.archive.org/web/{stamp}/{original}"})
    with open(args.out, "w", encoding="utf8") as handle:
        json.dump({"note": "польские прайс-листы производителей (копии web.archive.org), только названия колонок",
                   "rows": rows}, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    print(f"lists={len(rows)} models={len({(r['brand'], r['model']) for r in rows})}")


if __name__ == "__main__":
    main()
