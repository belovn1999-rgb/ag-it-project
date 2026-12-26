#!/usr/bin/env python3
"""The Chinese catalog (B61-ASIA, docs/MODEL-ASIA.md, 2026-12-08) — same order as the Korean one
(tools/build-kr-catalog.py, whose helpers this reuses).

First voice: Wikipedia (en, zh) — data/model-cn-wiki.json, a generation per row with its engines. Confirming voices:
  - MIIT register — NOT USED (2026-12-08): the search of yhgscx.miit.gov.cn is guarded by a slider check against
    automatic use («检测到非人为操作»); asking its service directly goes around that check, so the data was deleted and
    the importer removed. The code below reads data/cn-miit.json only if such a file is ever obtained the allowed way
    (an official download or the owner's own export); without it the MIIT voice is silent. It was meant as:
    the official declaration of every type on sale —
    displacement, rated power (kW), motor peak power, gearbox type, month of publication; a row belongs to a
    generation by its month (two years in common or within the generation; not when it fits another generation of
    the model as well); engine — same energy kind and displacement ± 30 ml; power ± 3 % (ICE: rated power; EV: motor
    peak power); gearbox — by type (MT / AT / CVT / DCT);
  - the European registers and the European catalog (B61) for models sold in Europe under their name or another;
  - ultimatespecs generation pages of the Chinese makers.
Popularity: data/cn-sales.json — CPCA retail figures as republished by CarNewsChina (an estimate).

    python3 tools/build-cn-catalog.py -> data/model-engines-cn.csv
"""
import collections
import csv
import importlib.util
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("kr", os.path.join(ROOT, "tools", "build-kr-catalog.py"))
kr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kr)

WIKI = os.path.join(ROOT, "data", "model-cn-wiki.json")
OUT = os.path.join(ROOT, "data", "model-engines-cn.csv")
FUEL = {"gasoline": "бензин", "diesel": "дизель", "hybrid": "гибрид", "plug-in hybrid": "plug-in гибрид",
        "range extender": "EREV (электро с генератором)", "electric": "электро",
        "mild hybrid": "бензин"}  # tables: all MHEV there are petrol turbos (25.12)
ELECTRIC = {"hybrid": "HEV", "plug-in hybrid": "PHEV", "range extender": "EREV", "electric": "EV"}
COLUMNS = ["Марка", "Модель", "Название (родное)", "Поколение", "Годы", "Рестайлинг, год", "Кузов", "Версия", "Топливо",
           "Электрификация", "Объём, см³", "Мощность, л.с.", "Мощность, кВт", "Коробка", "Привод", "Рынок",
           "Линии (комплектации)", "Место по продажам в Китае (оценка)", "Продажи в Китае, шт. (оценка)",
           "Подтверждение: мотор", "Подтверждение: мощность", "Подтверждение: коробка", "Подтверждение: привод",
           "Второй источник", "Примечание", "Источник"]
# Names of the European market (registers, B61, ultimatespecs) for Chinese-market models.
EU_NAMES = {("BYD", "Yuan Plus"): ["Atto 3", "ATTO 3"], ("BYD", "Han"): ["Han", "HAN"], ("BYD", "Song Plus"): ["Seal U"], ("BYD", "Seagull"): ["Dolphin Surf"],
            ("BYD", "Song L"): ["Sealion 7"], ("BYD", "Sealion 06"): ["Seal U"], ("BYD", "Yuan Up"): ["Atto 2"],
            ("BYD", "Seal 06"): ["Seal 6"], ("Geely", "Xingyue L"): ["Monjaro"], ("Geely", "Galaxy E5"): ["EX5", "E5"],
            ("Geely", "Galaxy Starship 7"): ["Starray EM-i"], ("Geely", "Xingyuan"): ["EX2"], ("Chery", "Tiggo 8"): ["Tiggo 8"],
            ("Haval", "Big Dog"): ["Dargo"], ("Changan", "CS75 Plus"): ["CS75"], ("Deepal", "S05"): ["S05"],
            ("Leapmotor", "C10"): ["C10"], ("Xpeng", "X9"): ["X9"], ("Zeekr", "009"): ["009"], ("Buick", "Envision"): ["Envision"],
            ("Volkswagen", "Tiguan L"): ["Tiguan Allspace"], ("Volkswagen", "Tayron"): ["Tayron"], ("Volkswagen", "Sagitar"): ["Jetta"],
            ("Volkswagen", "Magotan"): ["Passat"], ("Audi", "A6L"): ["A6"], ("Audi", "Q5L"): ["Q5"], ("Toyota", "Frontlander"): ["Corolla Cross"],
            ("Toyota", "Wildlander"): ["RAV4", "RAV4 Prime"],
               ("Toyota", "RAV4"): ["RAV4", "RAV4 Prime"], ("Honda", "Breeze"): ["CR-V"], ("Nissan", "Sylphy"): ["Sylphy", "Sentra"]}
MIIT_PREFIX = re.compile(r"^(?:(?:比亚迪|吉利银河|吉利|长安|奇瑞|哈弗|魏牌|AITO|问界|理想|广汽|埃安|传祺|岚图|风行|东风|奔腾|五菱|宝骏|别克|大众|奥迪|奔驰|梅赛德斯-奔驰|日产|东风日产|丰田混合动力|丰田|本田|广汽丰田|一汽丰田|捷途|深蓝|零跑|小鹏|极氪|极狐|小米|腾势|方程豹|新|全新|E-POWER)\s*)+", re.I)
# The maker of the register record must be the brand's Chinese maker: «汉兰达» (Toyota Highlander) is not BYD «汉»,
# «汉腾» is another maker, a VW AG import is not the FAW-VW car.
MAKERS = {"BYD": "比亚迪", "Denza": "比亚迪|腾势", "Fang Cheng Bao": "比亚迪", "Geely": "吉利|浙江|领克|宁波|成都|晋中|湘潭|贵州|济南|宝鸡",
          "Zeekr": "极氪|吉利|浙江", "Leapmotor": "零跑", "Xpeng": "小鹏|肇庆", "Arcfox": "北京|北汽|蓝谷", "Xiaomi": "小米",
          "Changan": "长安", "Deepal": "长安|深蓝", "Chery": "奇瑞", "Jetour": "奇瑞|捷途", "Haval": "长城", "Wey": "长城",
          "Aito": "赛力斯|金康", "Li Auto": "理想|车和家|常州", "GAC Aion": "广汽|埃安", "GAC Trumpchi": "广汽",
          "Voyah": "岚图|东风", "Dongfeng Forthing": "东风柳州|东风", "Bestune": "一汽", "Wuling": "五菱",
          "Buick": "上汽通用|上海通用", "Volkswagen": "上汽大众|上海大众|一汽-大众|一汽—大众|大众汽车（安徽）|大众汽车\\(安徽\\)",
          "Audi": "一汽-大众|一汽—大众|奥迪一汽|上汽奥迪", "Mercedes-Benz": "北京奔驰", "Nissan": "东风汽车有限公司|东风日产",
          "Toyota": "丰田", "Honda": "本田"}
LATIN_SUFFIX = re.compile(r"^(DM|EV|PHEV|HEV|PRO|MAX|E-POWER)", re.I)


def _kind(char):
    return "d" if char.isdigit() else "l" if re.match(r"[A-Za-z]", char) else "h" if "\u4e00" <= char <= "\u9fff" else ""


def miit_prefix(usual, key):
    """usual (spaces removed, upper) starts with key and the key ends there: «速腾1.4T自动», «比亚迪汉,比亚迪e9»,
    «传祺M6PRO», «海豹06DM-I» — yes; «汉兰达» for 汉, «唐L» for 唐, «缤果PLUS» for 缤果, «迈腾旅行版» — no."""
    if not usual.startswith(key):
        return False
    rest = usual[len(key):]
    if not rest:
        return True
    a, b = _kind(key[-1]), _kind(rest[0])
    if b == "h":
        return rest.startswith(("·经典", "经典"))  # the previous generation still on sale («轩逸·经典»), see below
    if a == b == "d":
        return rest[0] == "." and False
    if b == "l":
        return bool(LATIN_SUFFIX.match(rest))
    if b == "d" and a == "h":
        return bool(re.match(r"\d\.\d", rest))
    return True


def energy(rec):
    """MIIT record -> energy kind: displacement and motor power -> plug-in; motor only -> ev; else ice."""
    cc = int(rec.get("displacement") or 0)
    motor = rec.get("peakPower") or rec.get("driveMotorPeakPower")
    if cc and motor:
        return "phev"
    if not cc and motor:
        return "ev"
    return "ice" if cc else ""


# 25.12: a mild hybrid (48 V, MHEV, eAssist) — Wikipedia batches wrote it now as «hybrid», now as «gasoline»/«diesel».
# The catalog keeps the fuel the portals show (petrol or diesel, PROJECT_BRAIN §5) and marks «MHEV» in «Электрификация»
# (the preferential excise of a hybrid needs it); the manufacturer table writes it as «MHEV», matched as a combustion engine.
MILD = re.compile(r"mild[- ]?hybrid|\bm?HEV 48|\bMHEV\b|\bmHEV\b|(?<![\d.])48 ?V\b|eAssist", re.I)


def is_mild(engine):
    return bool(MILD.search(engine.get("name") or ""))


def fuel_of(engine):
    fuel = (engine.get("fuel") or "").lower()
    if is_mild(engine) and fuel in ("hybrid", "gasoline", "diesel", ""):
        return "diesel" if fuel == "diesel" or re.search(r"diesel|CRDi|\bTDI\b|\d0d\b|B47|B57", engine.get("name") or "", re.I) else "gasoline"
    return fuel


def fam_of(engine):
    if is_mild(engine):
        return "ice"
    fuel = (engine.get("fuel") or "").lower()
    if fuel in ("plug-in hybrid", "range extender"):
        return "phev"
    if fuel == "electric":
        return "ev"
    if fuel == "hybrid":
        return "hev"
    return "ice"


# The new list writes codes (the page's own formatter): 1 手动, 2 自动, 3 无级, 4 双离合, 5 MT, 6 AT, 7 AMT, 8 CVT, 9 DCT,
# 10 其它, 11 中央减速器 (single reduction); drive (dictionary FC_DRIVER_MODEL): 1 front, 2 rear, 3–5 all-wheel.
BOX_CODE = {"1": "MT", "2": "AT", "3": "CVT", "4": "DCT", "5": "MT", "6": "AT", "7": "AMT", "8": "CVT", "9": "DCT", "11": "减速器"}
DRIVE_CODE = {"1": "FWD", "2": "RWD", "3": "AWD", "4": "AWD", "5": "AWD"}


def box_type(text):
    text = BOX_CODE.get(str(text or ""), text or "").upper()
    if "减速器" in text or "固定速比" in text or "固定齿比" in text or "单速" in text:
        return "single"
    if ("MT" in text and "AMT" not in text or "手动" in text
            or "MANUAL" in text and "AUTO" not in text and "手自一体" not in text):
        return "m"
    if "CVT" in text or "无级" in text:
        return "cvt"
    # 25.12: «7-speed Steptronic dual-clutch» (Wikipedia, BMW) is a DCT too.
    if "DCT" in text or "DSG" in text or "双离合" in text or "WDCT" in text or "DUAL-CLUTCH" in text or "DUAL CLUTCH" in text:
        return "dct"
    if "DHT" in text or "E-CVT" in text or "ECVT" in text or "单速" in text or "REDUCTION" in text or "1-SPEED" in text:
        return "single"
    # 25.12: «8速手自一体变速箱» (BMW, Volvo tables) — an automatic with manual mode, «手自一体».
    if "AT" in text or "自动" in text or "手自一体" in text:
        return "at"
    return ""


def miit_month(rec):
    m = re.match(r"(\d{4})", rec.get("publicTime") or rec.get("activationDate") or "")
    return int(m.group(1)) if m else None


def load_miit(wiki):
    """{(brand, model, generation): [records]} — each record to one generation or to none."""
    path = os.path.join(ROOT, "data", "cn-miit.json")
    out = collections.defaultdict(list)
    if not os.path.exists(path):
        return out
    data = json.load(open(path, encoding="utf8"))
    records = data.get("old", []) + data.get("new", [])
    models = collections.defaultdict(list)
    for gen in wiki:
        models[(gen["brand"], gen["model"])].append(gen)
    keys = []
    for (brand, model), gens in models.items():
        for name in {n for g in gens for n in (g.get("miit_names") or [g.get("native_name") or ""])}:
            name = MIIT_PREFIX.sub("", name.split("(")[0].split("（")[0].strip()).replace(" ", "").upper()
            if name:
                keys.append((name, brand, model))
    keys.sort(key=lambda k: -len(k[0]))
    for rec in records:
        usual = MIIT_PREFIX.sub("", (rec.get("usualName") or "").strip()).replace(" ", "").upper()
        maker = rec.get("oversrasName") or ""
        hit = next(((b, m) for k, b, m in keys if miit_prefix(usual, k) and re.search(MAKERS.get(b, "^$"), maker)), None)
        year = miit_month(rec)
        if not hit or not year:
            continue
        gens = [g for g in models[hit] if kr.span(g.get("years"))]
        if "经典" in usual:  # «Classic»: the previous generation, built alongside the new one
            gens = [g for g in gens if re.search(r"classic|经典", (g.get("generation") or "") + (g.get("notes") or ""), re.I)]
        chosen = [g for g in gens if kr.span(g["years"])[0] <= year <= kr.span(g["years"])[1]]
        if len(chosen) > 1:  # the first year of a generation is also the last of the previous one: the newer wins only if the older ended before
            chosen = [g for g in chosen if kr.span(g["years"])[0] < year] or chosen
        if len(chosen) == 1:
            out[(hit[0], hit[1], chosen[0].get("generation", ""))].append(rec)
    return out


def miit_same(rec, engine):
    fam = fam_of(engine)
    kind = energy(rec)
    cc = engine.get("cc") or (round(kr.litres(engine.get("name")) * 1000) if kr.litres(engine.get("name")) else None)
    if fam == "ev":
        return kind == "ev"
    if fam == "phev":
        return kind == "phev" and cc and abs(int(rec["displacement"]) - cc) <= 30
    if fam == "hev":  # Toyota / Honda hybrids are declared as conventional vehicles
        return kind in ("ice", "phev") and cc and abs(int(rec["displacement"]) - cc) <= 30 and box_type(rec.get("transmissionType")) in ("cvt", "single", "")
    return kind == "ice" and cc and abs(int(rec["displacement"]) - cc) <= 30


def sales(wiki):
    path = os.path.join(ROOT, "data", "cn-sales.json")
    if not os.path.exists(path):
        return {}
    rows = json.load(open(path, encoding="utf8"))["rows"]
    units = collections.Counter()
    seen = set()
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    models = {(g["brand"], g["model"]) for g in wiki}
    for row in rows:
        name = norm(row["model"])
        hit = None
        for brand, model in sorted(models, key=lambda k: -len(k[1])):
            m = norm(model)
            if m and (name.endswith(m) or name.endswith(norm(brand) + m)) and (norm(brand)[:4] in name or len(m) >= 4):
                hit = (brand, model)
                break
        if hit:
            seen.add(hit)
            if row["period"] in ("2024", "2025"):
                units[hit] += row["units"]
    ranked = sorted(seen, key=lambda k: (-units[k], k))  # ties by name: same place on every run
    return {k: (i + 1, units[k] or "") for i, k in enumerate(ranked)}


# The US EPA register (data/model-engines-us.csv) for Chinese-market models built on the same platform and sold in the
# US under a US name: engine, gearbox, drive. Honda Odyssey of China is the Japanese Odyssey, not the US one — none.
CN_US_NAMES = {("Toyota", "Frontlander"): ["Corolla Cross"], ("Toyota", "Wildlander"): ["RAV4", "RAV4 Prime"],
               ("Toyota", "RAV4"): ["RAV4", "RAV4 Prime"], ("Honda", "Breeze"): ["CR-V"],
               ("Honda", "Odyssey"): [], ("Nissan", "Sylphy"): ["Sentra"], ("Volkswagen", "Sagitar"): ["Jetta"],
               ("Volkswagen", "Tiguan L"): ["Tiguan"], ("Volkswagen", "Tharu"): ["Taos"], ("Audi", "A6L"): ["A6"],
               ("Audi", "Q5L"): ["Q5"], ("Mercedes-Benz", "C-Class L"): ["C-Class"], ("Mercedes-Benz", "GLC L"): ["GLC-Class"],
               ("Buick", "Envision S"): ["Envision"]}


# ultimatespecs folder names of the makers of the Chinese catalog (the same maker sells its China models in Europe,
# or describes them as Chinese: VW Magotan, Lavida, Tayron; Honda Elysion).
CN_SPECS_BRANDS = {b: [b] for b in ("BYD", "Volkswagen", "Toyota", "Honda", "Audi", "Mercedes-Benz", "Nissan", "Buick",
                                     "Leapmotor", "Geely", "Chery", "Haval", "Zeekr", "Denza", "Voyah", "Wey")}
CN_SPECS_BRANDS.update({"Xpeng": ["XPeng"], "Aito": ["SERES", "Seres"], "Wey": ["WEY", "Wey"], "Changan": ["Changan"]})


def specs_ev(pages, brand, model, years, kw, siblings=()):
    """Electric versions of ultimatespecs with the same motor power (± 2 kW) in the same years — the voice for EVs,
    whose rows carry no cm³ (specs_for compares engines by litres)."""
    gen = kr.span(years)
    if not gen or not kw:
        return []
    names = {n.lower() for n in [model] + kr.US_NAMES.get((brand, model), []) + kr.EU_NAMES.get((brand, model), [])}
    names |= {p.strip().lower() for n in list(names) for p in n.split("/")}
    found = []
    for make in kr.US_BRANDS.get(brand, [brand]):
        for page in pages.get(make, []):
            if not any(page["name"] == n or page["name"].startswith(n + " ") for n in names):
                continue
            their = page["years"]
            if min(their[1], gen[1]) - max(their[0], gen[0]) + 1 < 1:
                continue
            mine = kr.overlap_years(their, gen)
            if any(other != gen and kr.overlap_years(their, other) > mine for other in siblings):
                continue
            found += [v for v in page["versions"] if v["fuel"] == "ev" and abs(v["kw"] - kw) <= 2]
    return found


TABLES = os.path.expanduser("~/.cache/autogood/vin-china/china-cn")


# Makers' tables read by the «Азия: база» chat (26.12), same format as VIN Check's.
OWN_TABLES = os.path.join(ROOT, "data", "cn-tables")


# Sites whose tables the owner ordered out of the base (26.12: audi.cn forbids copying). The cached files stay where
# the VIN Check chat put them; the build does not read them.
REMOVED = ("audi.cn",)


def load_tables(path=TABLES):
    """Makers' spec tables (配置表) collected by the VIN Check chat (mantexlab-tools, branch vin-option-lists,
    platform/resources/data/vin-options/china-cn; copy in ~/.cache/autogood/vin-china): {(brand, model, generation): [table]}.
    Key «Марка|Модель|Поколение» is the same as in model-cn-wiki.json."""
    out = collections.defaultdict(list)
    for folder in (path, OWN_TABLES):
        for f in sorted(glob.glob(os.path.join(folder, "*", "*.json"))):
            d = json.load(open(f, encoding="utf8"))
            # 26.12: some cached Ford links came with «?модель=» instead of «?model=» and do not open.
            d["source"] = (d.get("source") or "").replace("?модель=", "?model=")
            if any(site in d["source"] for site in REMOVED):
                continue
            if d.get("key") and d.get("engines"):
                out[tuple(d["key"].split("|", 2))].append({**d, "file": os.path.relpath(f, folder)})
    return out


MULTI = re.compile(r" or | / |/| and |, ", re.I)


def table_box(text):
    text = text or ""
    # 24.12: «混动专用变速箱» / «混合动力专用变速器» — the hybrid's dedicated gearbox (DHT) by its Chinese name.
    if "EHS" in text or "电混" in text or "DHT" in text.upper() or "混动专用" in text or "混合动力专用" in text:
        return "dht"
    return box_type(text)


def table_same(t, engine, kw):
    """The table's engine is this catalog engine: same kind, cc ± 60, ICE power ± 2 kW (EV — motor ± 2 kW); a PHEV whose
    name lists the motor kW must have the table's motor among them."""
    fam = fam_of(engine)
    kind = {"PHEV": "phev", "EREV": "phev", "EV": "ev", "HEV": "hev"}.get(t.get("electrification") or "", "ice")
    if kind != fam:
        return False
    if fam == "ev":
        if kw and t.get("motor_kw"):
            return abs(t["motor_kw"] - kw) <= 2
        # 25.12: Wikipedia often gives no motor power for a Chinese EV («EV, 47.5 kWh battery, motor power not
        # stated»): the same battery (kWh ± 1, as both names write it) is the same version.
        ours_kwh, their_kwh = kr.kwh(engine.get("name")), kr.kwh(t.get("name"))
        return bool(ours_kwh and their_kwh and abs(ours_kwh - their_kwh) <= 1.0)
    if engine.get("cc") and t.get("cc") and abs(engine["cc"] - t["cc"]) > 60:
        return False
    ps = engine.get("ps")
    if not kw and not ps and fam in ("ice", "hev", "phev"):
        # No power in the catalog: the same displacement (cc, or litres in the name «1.5 TSI») is enough for «мотор».
        cc = engine.get("cc")
        if not cc:
            m = re.search(r"(?<![\d.])([0-4]\.\d)\s?(?:L|T|TSI|TFSI)?\b", engine.get("name") or "")
            cc = round(float(m.group(1)) * 1000) if m else None
        return bool(cc and t.get("cc") and abs(cc - t["cc"]) <= 60)
    if fam == "phev" and t.get("motor_kw") and not t.get("power_kw") and not t.get("power_ps"):
        # 25.12: a range extender's table gives only the drive motor (Aito M7 «1.5T EREV 227 kW RWD»): the same
        # displacement (checked above) and the same motor — our kW or a «NNN kW motor» of our name.
        motors = {int(m) for m in re.findall(r"(\d{2,3}) ?kW", engine.get("name") or "")} | ({round(kw)} if kw else set())
        return any(abs(t["motor_kw"] - m) <= 2 for m in motors)
    power = (kw and t.get("power_kw") and abs(t["power_kw"] - kw) <= 2) or (ps and t.get("power_ps") and abs(t["power_ps"] - ps) <= 3)
    if not power:
        return False
    if fam == "phev":
        motors = {int(m) for m in re.findall(r"(\d{2,3}) ?kW (?:motor|PMSM|front|rear)", engine.get("name") or "")}
        motors |= {int(m) for m in re.findall(r"motor (\d{2,3}) ?kW", engine.get("name") or "")}
        if motors and t.get("motor_kw") and t["motor_kw"] not in motors:
            return False
    return True


# A version Wikipedia ties to another country («(Thailand)», «Pakistan launch») without naming China.
ABROAD = re.compile(r"export|not sold in china|europe|thailand|pakistan|russia|australia|brazil|malaysia|indonesia|iran")


def own_voice(status, source):
    """The status of a field of an added engine: its own source plus the other bases, never Wikipedia."""
    others = [v for v in status.partition(": ")[2].split(" + ") if v and "Википедия" not in v and "asia-fixes" not in v]
    voices = [source] + [v for v in others if v != source]
    return ("подтверждено: " if len(voices) > 1 else "одна база: ") + " + ".join(voices)


def abroad(engine):
    """26.12: the makers' tables are the Chinese home range, so they say nothing about an export version. Wikipedia's
    «global» alone is not enough (it covers versions sold in China too): the name must say export."""
    market, name = engine.get("market") or "", (engine.get("name") or "").lower()
    if market == "CN":
        return False
    return market not in ("", "global") or bool(ABROAD.search(name)) and ("china" not in name or "not sold in china" in name)


def drive_fits(t, engine):
    """26.12: a FWD table (DM-i) says nothing about the gearbox of the AWD version (DM-p) with the same engine."""
    ours = kr.drives(engine.get("drive"))
    return not ours or not t.get("drive") or t["drive"] in ours


def maker_power(engine, ps, kw, theirs_t):
    """26.12: en.wikipedia writes some Chinese engines in English hp (0.7457 kW), which read as л.с. is 1.4 % low
    («179 hp» = 133 kW = 181 л.с.). Where the maker's table confirms the engine, its kW wins. A hybrid's «кВт» is the
    engine's, not the motor's or the system's."""
    fam = fam_of(engine)
    theirs = {t.get("motor_kw" if fam == "ev" else "power_kw") for t in theirs_t} - {None, 0}
    if len(theirs) == 1:
        maker = theirs.pop()
        if kw and ps and maker != kw and abs(maker - kw) <= 3:
            return round(maker * 1.35962), maker
    if fam in ("phev", "hev") and ps and kw and abs(ps * 0.7355 - kw) > 0.05 * ps * 0.7355:
        return ps, round(ps * 0.7355)
    return ps, kw


def main():
    wiki = kr.asia_fixes.apply(json.load(open(WIKI, encoding="utf8"))["rows"], "china")
    miit = load_miit(wiki)
    eu = kr.load_eu()
    b61 = kr.load_b61()
    kr.US_BRANDS.update(CN_SPECS_BRANDS)
    kr.US_NAMES.update(CN_US_NAMES)
    epa = kr.load_epa()
    pages = kr.load_specs_pages()
    ranks = sales(wiki)
    kr.EU_NAMES.update(EU_NAMES)
    spans = collections.defaultdict(list)
    for gen in wiki:
        if kr.span(gen.get("years")):
            spans[(gen["brand"], gen["model"])].append(kr.span(gen.get("years")))
    tables = load_tables()
    rows, counts = [], collections.Counter()
    used_t = set()
    for gen in wiki:
        recs = miit.get((gen["brand"], gen["model"], gen.get("generation", "")), [])
        for engine in gen.get("engines") or []:
            ps = engine.get("ps") or (round(engine["kw"] * 1.36) if engine.get("kw") else None)
            kw = engine.get("kw") or (round(ps * 0.7355) if ps else None)
            status = {"мотор": "одна база: Википедия", "мощность": "", "коробка": "", "привод": ""}
            mine = [r for r in recs if miit_same(r, engine)]
            if mine:
                status["мотор"] = kr.add_voice(status["мотор"], "реестр Китая (MIIT)")
                fam = fam_of(engine)
                their_kw = {int(r[k]) for r in mine for k in (("peakPower", "driveMotorPeakPower") if fam == "ev" else ("ratedPower", "maximumNetPower")) if (r.get(k) or "").isdigit()}
                if kw and their_kw and any(abs(t - kw) <= max(2, 0.03 * kw) for t in their_kw) and fam in ("ice", "ev"):
                    status["мощность"] = kr.add_voice(status["мощность"] or "одна база: Википедия", "реестр Китая (MIIT)")
                ours = box_type(engine.get("gearbox"))
                theirs = {box_type(r.get("transmissionType")) for r in mine} - {""}
                if ours and ours in theirs:
                    status["коробка"] = kr.add_voice(status["коробка"] or "одна база: Википедия", "реестр Китая (MIIT, тип)")
                ours_drive = kr.drives(engine.get("drive"))
                their_drive = {DRIVE_CODE.get(str(r.get("drivingType"))) for r in mine} - {None}
                if ours_drive & their_drive:
                    status["привод"] = kr.add_voice(status["привод"] or "одна база: Википедия", "реестр Китая (MIIT)")
            engine_kr = dict(engine)
            if fam_of(engine) == "phev":
                engine_kr["fuel"] = "plug-in hybrid"
            us = kr.epa_for(epa, gen["brand"], gen["model"], gen.get("years"), engine_kr, spans[(gen["brand"], gen["model"])])
            if us:
                status["мотор"] = kr.add_voice(status["мотор"], "EPA")
                ours_box = kr.gearboxes(engine.get("gearbox"))
                us_box = {kr.us_gearbox(r["Коробка"]) for r in us} - {""}
                if ours_box & us_box:
                    status["коробка"] = kr.add_voice(status["коробка"] or "одна база: Википедия", "EPA")
                us_drive = {{"передний": "FWD", "полный": "AWD", "задний": "RWD"}.get(r["Привод"]) for r in us} - {None}
                if us_drive & kr.drives(engine.get("drive")):
                    status["привод"] = kr.add_voice(status["привод"] or "одна база: Википедия", "EPA")
            europe = kr.eu_for(eu, gen["brand"], gen["model"], gen.get("years"), engine_kr, spans[(gen["brand"], gen["model"])])
            europe += kr.b61_for(b61, gen["brand"], gen["model"], gen.get("years"), engine_kr, spans[(gen["brand"], gen["model"])])
            for src in sorted({r["src"] for r in europe}):
                rows_src = [r for r in europe if r["src"] == src]
                status["мотор"] = kr.add_voice(status["мотор"], src)
                if kw and fam_of(engine) in ("ice", "ev") and any(r["kw"] and abs(r["kw"] - kw) <= 2 for r in rows_src):
                    status["мощность"] = kr.add_voice(status["мощность"] or "одна база: Википедия", src)
                types = {"m" if b.endswith("MT") else "a" for b in kr.gearboxes(engine.get("gearbox"))}
                their_types = set("".join(r.get("box") or "" for r in rows_src))
                if types and their_types and types & their_types:
                    status["коробка"] = kr.add_voice(status["коробка"] or "одна база: Википедия", src + " (тип)")
                ours_drive = kr.drives(engine.get("drive"))
                their_drive = set("".join(r["drive"] for r in rows_src))
                if ("AWD" in ours_drive and "4" in their_drive) or (ours_drive and "AWD" not in ours_drive and their_drive == {"2"}):
                    status["привод"] = kr.add_voice(status["привод"] or "одна база: Википедия", src)
            spec = kr.specs_for(pages, gen["brand"], gen["model"], gen.get("years"), engine_kr, spans[(gen["brand"], gen["model"])]) \
                if fam_of(engine) != "ev" else []
            if fam_of(engine) == "ev":
                spec = specs_ev(pages, gen["brand"], gen["model"], gen.get("years"), kw, spans[(gen["brand"], gen["model"])])
                if spec:
                    status["мощность"] = kr.add_voice(status["мощность"] or "одна база: Википедия", "ultimatespecs")
                    spec = []
            if spec:
                status["мотор"] = kr.add_voice(status["мотор"], "ultimatespecs")
                if ps and any(abs(v["ps"] - ps) <= 0.03 * ps for v in spec):
                    status["мощность"] = kr.add_voice(status["мощность"] or "одна база: Википедия", "ultimatespecs")
            src_t = "таблица производителя (配置表)"
            theirs_t = [] if abroad(engine) else [
                t for tab in tables.get((gen["brand"], gen["model"], gen.get("generation", "")), [])
                for t in tab["engines"] if table_same(t, engine, kw)]
            used_t.update(id(t) for t in theirs_t)
            ps, kw = maker_power(engine, ps, kw, theirs_t)
            if theirs_t:
                status["мотор"] = kr.add_voice(status["мотор"], src_t)
                if fam_of(engine) in ("ice", "ev", "phev", "hev") and (kw or engine.get("ps")):
                    status["мощность"] = kr.add_voice(status["мощность"] or "одна база: Википедия", src_t)
                # Our DHT is the table's DHT (24.12: box_type() gave «single» to «3-speed DHT», the table «dht»).
                ours = table_box(engine.get("gearbox"))
                if "E-CVT" in (engine.get("gearbox") or "").upper():
                    ours = "dht"
                if ours and ours in {table_box(t.get("transmission_native")) for t in theirs_t if drive_fits(t, engine)}:
                    status["коробка"] = kr.add_voice(status["коробка"] or "одна база: Википедия", src_t)
                if kr.drives(engine.get("drive")) & {t.get("drive") for t in theirs_t}:
                    status["привод"] = kr.add_voice(status["привод"] or "одна база: Википедия", src_t)
            # 25.12: «6-speed manual / 6-speed automatic», «FWD or AWD» — several values for one version are not a
            # fact about that version; a second source matching one of them confirms nothing.
            for name, field in (("коробка", "gearbox"), ("привод", "drive")):
                if MULTI.search(re.sub(r"\([^)]*\)", "", engine.get(field) or "")) and status[name].startswith("подтверждено"):
                    status[name] = "одна база: Википедия (несколько значений)"
            kr.asia_fixes.demote(status, engine)
            for name, value in status.items():
                if value:
                    counts[(name, value.split(":")[0])] += 1
            rank = ranks.get((gen["brand"], gen["model"]), ("", ""))
            rows.append({
                "Марка": gen["brand"], "Модель": gen["model"], "Название (родное)": gen.get("native_name", ""),
                "Поколение": gen.get("generation", ""), "Годы": gen.get("years", ""),
                "Рестайлинг, год": ", ".join(map(str, gen.get("facelifts") or [])), "Кузов": ", ".join(gen.get("bodies") or []),
                "Версия": engine.get("name", ""), "Топливо": FUEL.get(fuel_of(engine), engine.get("fuel") or ""),
                "Электрификация": "MHEV" if is_mild(engine) else ELECTRIC.get((engine.get("fuel") or "").lower(), ""),
                "Объём, см³": engine.get("cc") or "", "Мощность, л.с.": ps or "", "Мощность, кВт": kw or "",
                "Коробка": engine.get("gearbox") or "", "Привод": engine.get("drive") or "", "Рынок": engine.get("market", ""),
                "Линии (комплектации)": "; ".join(gen.get("trims") or []),
                "Место по продажам в Китае (оценка)": rank[0], "Продажи в Китае, шт. (оценка)": rank[1],
                "Подтверждение: мотор": status["мотор"],
                "Подтверждение: мощность": status["мощность"] or ("одна база: Википедия" if ps else ""),
                "Подтверждение: коробка": status["коробка"] or ("одна база: Википедия" if engine.get("gearbox") else ""),
                "Подтверждение: привод": status["привод"] or ("одна база: Википедия" if engine.get("drive") else ""),
                "Второй источник": "реестр MIIT: " + ", ".join(sorted({r.get("vehicleNumber") or r.get("vehicleModel") or "" for r in mine})[:3]) if mine else "",
                "Примечание": gen.get("notes", ""), "Источник": engine.get("sources") or " ".join(gen.get("sources") or []),
                **({f"Подтверждение: {f}": own_voice(status[f], engine.get("source_name") or "список производителя") if have else ""
                    for f, have in (("мотор", True), ("мощность", ps), ("коробка", engine.get("gearbox")), ("привод", engine.get("drive")))}
                   if engine.get("added") else {}),
            })
    # Engines of the makers' tables that no Wikipedia engine matched: new versions (2026–2027 model years) or other
    # power figures — their own rows, one source, so nothing the maker publishes is lost.
    wiki_gen = {(g["brand"], g["model"], g.get("generation", "")): g for g in wiki}
    for key, tabs in sorted(tables.items()):
        gen = wiki_gen.get(key)
        if not gen:
            continue
        seen = set()
        for tab in tabs:
            for t in tab["engines"]:
                sig = (t.get("cc"), t.get("power_kw"), t.get("motor_kw"), t.get("drive"), t.get("transmission_native"))
                if id(t) in used_t or sig in seen:
                    continue
                seen.add(sig)
                kind = t.get("electrification") or "ICE"
                kw = t.get("motor_kw") if kind == "EV" else t.get("power_kw")
                ps = t.get("power_ps") or (round(kw * 1.36) if kw else "")
                name = t.get("name") or ""
                if t.get("engine_native"):
                    name += f" ({t['engine_native']})"
                if kind == "PHEV" and t.get("motor_kw") and "kW +" not in name:
                    name += f" + motor {t['motor_kw']} kW"
                one = "одна база: таблица производителя (配置表)"
                rank = ranks.get((gen["brand"], gen["model"]), ("", ""))
                rows.append({
                    "Марка": gen["brand"], "Модель": gen["model"], "Название (родное)": gen.get("native_name", ""),
                    "Поколение": gen.get("generation", ""), "Годы": gen.get("years", ""),
                    "Рестайлинг, год": ", ".join(map(str, gen.get("facelifts") or [])), "Кузов": ", ".join(gen.get("bodies") or []),
                    "Версия": name, "Топливо": FUEL.get((t.get("fuel") or "").lower(), t.get("fuel") or ""),
                    "Электрификация": {"PHEV": "PHEV", "EV": "EV", "HEV": "HEV", "EREV": "EREV", "MHEV": "MHEV"}.get(kind, ""),
                    "Объём, см³": t.get("cc") or "", "Мощность, л.с.": ps, "Мощность, кВт": kw or "",
                    "Коробка": t.get("transmission_native") or "", "Привод": t.get("drive") or "", "Рынок": "CN",
                    "Линии (комплектации)": "; ".join(tr.get("name_native") or tr.get("name") or "" for tr in tab.get("trims") or []
                                                      if (tr.get("engine") or "") == t.get("name")),
                    "Место по продажам в Китае (оценка)": rank[0], "Продажи в Китае, шт. (оценка)": rank[1],
                    "Подтверждение: мотор": one, "Подтверждение: мощность": one if kw else "",
                    "Подтверждение: коробка": one if t.get("transmission_native") else "",
                    "Подтверждение: привод": one if t.get("drive") else "",
                    "Второй источник": "", "Примечание": f"Только в таблице производителя ({tab.get('title_native', '')}, "
                    f"модельный год {tab.get('model_year') or '—'}); в Википедии такой версии нет или мощность другая.",
                    "Источник": tab.get("source", ""),
                })
                counts[("таблица производителя", "новая версия")] += 1
    with open(OUT, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS, delimiter=";", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    top = {k for k, (place, _u) in ranks.items() if place and place <= 30}
    sel = [r for r in rows if (r["Марка"], r["Модель"]) in top]
    if sel:
        share = {k: round(100 * sum(r["Подтверждение: " + k].startswith("подтверждено") for r in sel) / len(sel))
                 for k in ("мотор", "мощность", "коробка", "привод")}
        print(f"топ-30 Китая (оценка по CPCA): {len(sel)} версий, подтверждено двумя источниками, %: {share}")
    print(f"{len(wiki)} generations, {len(rows)} engines, MIIT rows for {len(miit)} generations -> {os.path.relpath(OUT, ROOT)}")
    for key, n in sorted(counts.items()):
        print(" ", key, n)


if __name__ == "__main__":
    main()
