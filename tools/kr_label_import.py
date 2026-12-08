#!/usr/bin/env python3
"""The Korean fuel-label register as a voice of the Korean catalog (B61-ASIA, docs/MODEL-ASIA.md, 2026-12-08).

Korea Energy Agency (한국에너지공단) «자동차 표시연비 정보» — data.go.kr/data/15083023, a file dataset: «파일데이터는 로그인
없이 다운로드를 통해 이용하실 수 있습니다» (no login, no key), licence «이용허락범위 제한 없음». About 4 200 certified
versions of cars sold in Korea: model name, maker, class, type, fuel economy. The model name is the certification name
and carries the facts we need: generation code («쏘나타(DN8)», «K5(JF)»), engine size and fuel («2.0LPI», «1.6T-GDI»,
«2.2디젤», «하이브리드»), often the gearbox («6AT», «8DCT», «MT») and the drive («AWD», «4WD»), sometimes the model year
(«(15)», «_22MY»).

Kept: maker, the certification name, class, type, and what the name says (parsed below). Fuel economy is not kept.

    python3 tools/kr_label_import.py -> data/kr-label.json
"""
import csv
import io
import json
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.expanduser("~/.cache/autogood/registries/kr-label")
OUT = os.path.join(ROOT, "data", "kr-label.json")
PAGE = "https://www.data.go.kr/data/15083023/fileData.do"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128 Safari/537.36"

BRANDS = {"현대": "Hyundai", "기아": "Kia", "케이지모빌리티": "KG Mobility", "쌍용": "KG Mobility", "한국지엠": "Chevrolet Korea",
          "GM": "Chevrolet Korea", "르노코리아자동차(주)": "Renault Korea", "르노코리아 주식회사": "Renault Korea",
          "르노삼성": "Renault Korea"}


def curl(args):
    time.sleep(2)
    return subprocess.run(["curl", "-s", "-L", "--max-time", "120", "-A", UA] + args, capture_output=True).stdout


def download():
    """The page's own «다운로드» flow: the page, the file id, the file."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "kea-label.csv")
    if os.path.exists(path) and os.path.getsize(path) > 100000:
        return path
    jar = os.path.join(CACHE, "cookies.txt")
    page = curl(["-c", jar, "-b", jar, PAGE]).decode("utf8", "replace")
    detail = re.search(r'id="publicDataDetailPk"[^>]*value="([^"]+)"', page).group(1)
    info = json.loads(curl(["-c", jar, "-b", jar, "-X", "POST", "-H", "X-Requested-With: XMLHttpRequest", "-d",
                            f"publicDataDetailPk={detail}&publicDataPk=15083023&atchFileId=&fileDetailSn=1&publicDataTyCode=PR0051",
                            "https://www.data.go.kr/tcs/dss/selectFileDataDownload.do"]))
    curl(["-c", jar, "-b", jar, "-o", path,
          f"https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={info['atchFileId']}&fileDetailSn={info['fileDetailSn']}&dataNm=x"])
    return path


def fuel(name):
    up = name.upper()
    if "플러그인" in name or "PHEV" in up or "PLUG" in up:
        return "phev"
    if "하이브리드" in name or re.search(r"(?<![A-Z])HEV(?![A-Z])", up) or "HYBRID" in up:  # not «CHEVROLET»
        return "hev"
    if "수소" in name or "FCEV" in up or "넥쏘" in name:
        return "fcev"
    if "일렉트릭" in name or "전기" in name or re.search(r"(?<![A-Z])EV(?![A-Z])", up) or "ELECTRIC" in up:
        return "ev"
    if "LPI" in up or "LPG" in up or "LPLI" in up or "LPE" in up or "LPDI" in up:
        return "lpg"
    # «SCR» — urea after-treatment, diesel only («G4 렉스턴 2.2 7AT 2WD SCR»); «LET» — KGM's diesel family.
    if "디젤" in name or "DIESEL" in up or "CRDI" in up or "VGT" in up or "XDI" in up or re.search(r"(?<![A-Z])(LET|SCR)(?![A-Z])", up):
        return "diesel"
    return "petrol"


def gearbox(name):
    up = name.upper().replace("A/T", "AT").replace("M/T", "MT")
    out = {f"{n}{k}" for n, k in re.findall(r"(?<![\d.])(\d{1,2})\s*(AT|DCT|MT)(?![A-Z])", up)}
    out |= {f"{n}AT" for n in re.findall(r"(?<![\d.])(\d{1,2})단", name)}
    if re.search(r"(?<![A-Z\d])(AT|자동)(?![A-Z])", up) and not any(b.endswith(("AT", "DCT")) for b in out):
        out.add("a")
    if re.search(r"(?<![A-Z\d])(MT|수동)(?![A-Z])", up) and not any(b.endswith("MT") for b in out):
        out.add("m")
    if "CVT" in up or "IVT" in up:
        out.add("CVT")
    return sorted(out)


def drive(name):
    up = name.upper()
    out = set()
    if re.search(r"AWD|4WD|4X4|4륜|사륜|HTRAC|XDRIVE", up):
        out.add("AWD")
    if re.search(r"2WD|2륜|4X2", up):
        out.add("2WD")
    if "FWD" in up:
        out.add("FWD")
    if "RWD" in up:
        out.add("RWD")
    return sorted(out)


def year(name):
    """«_22MY», «(23)». Not «(15)»: it marks the 2015 label rules, not the year (K7 YG — on sale from 2016 — and the
    Euro 6 Porter carry it too)."""
    for m in re.finditer(r"\((\d\d)\)|(?<!\d)(\d\d)\s*MY", name.upper()):
        if m.group(1) != "15":
            return 2000 + int(m.group(1) or m.group(2))
    return None


def main():
    raw = open(download(), "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp949")
    rows = []
    for rec in csv.DictReader(io.StringIO(text)):
        name = re.sub(r"\s+", " ", (rec.get("모델명") or "")).strip()
        maker = (rec.get("제조(수입사)") or "").strip()
        if not name:
            continue
        litre = re.search(r"(?<![\d.])(\d)\.(\d{1,2})(?![\d])", name)
        code = re.match(r"[^(]*\(([^)]*)\)", name)
        family = fuel(name)
        if family == "petrol" and not litre:  # «아이오닉6 항속형 RWD»: no size and no fuel word — an EV, not known
            family = "unknown"
        rows.append({"maker": maker, "brand": BRANDS.get(maker, ""), "name": name, "class": rec.get("차종", ""),
                     "type": rec.get("유형", ""), "code": code.group(1).strip() if code else "",
                     "fuel": family, "litres": float(litre.group(0)) if litre else None,
                     "turbo": bool(re.search(r"T-?GDI|TURBO|터보|\dT(?![A-Z])|TGDI", name.upper())),
                     "gearbox": gearbox(name), "drive": drive(name), "year": year(name)})
    json.dump({"note": "Korea Energy Agency fuel-label register (data.go.kr/data/15083023, file 2026-04-24, no login, "
                       "licence without restriction); certification names parsed",
               "source": PAGE, "rows": rows}, open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=0)
    ours = [r for r in rows if r["brand"]]
    print(f"{len(rows)} rows, Korean makers {len(ours)}, with litres {sum(1 for r in ours if r['litres'])}, "
          f"gearbox {sum(1 for r in ours if r['gearbox'])}, drive {sum(1 for r in ours if r['drive'])} -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
