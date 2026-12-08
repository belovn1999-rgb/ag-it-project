#!/usr/bin/env python3
"""The Chinese official register — MIIT «中国汽车能源消耗量查询» (yhgscx.miit.gov.cn), a voice of the Chinese catalog
(B61-ASIA, docs/MODEL-ASIA.md, 2026-12-08).

The Ministry of Industry and Information Technology publishes the fuel / energy declaration of every passenger car
type approved for sale in China: maker, common name (通用名称, «轩逸», «比亚迪秦PLUS»), type code, displacement (ml),
rated power (kW; for EVs and PHEVs also the motor's peak power), gearbox type, month of publication and of withdrawal.
The public search page (no login, no captcha, no robots.txt) asks its own service; this asks the same service, one
request every 2 s, by the Chinese model names of the catalog (data/model-cn-wiki.json, field native_name, and extra
names). The old list («旧版», queryList) matches a part of the name; the new list («新版», queryNewList, 2025+) needs
the exact name — taken from the old list's answers.

Kept: maker, common name, type code, engine model (new list), displacement, power, motor power, gearbox, drive (new
list), energy type, publication / withdrawal dates. Fuel consumption is not kept.

    python3 tools/cn_miit_import.py -> data/cn-miit.json
"""
import hashlib
import json
import os
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.expanduser("~/.cache/autogood/registries/cn-miit")
OUT = os.path.join(ROOT, "data", "cn-miit.json")
WIKI = os.path.join(ROOT, "data", "model-cn-wiki.json")
API = "https://yhgscx.miit.gov.cn/fuel-consumption-center/fuel-consumption-center/fcSearchCtr/"
PAGE = "https://yhgscx.miit.gov.cn/fuel-consumption-web/mainPage"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128 Safari/537.36"
KEEP_OLD = ["oversrasName", "usualName", "vehicleNumber", "displacement", "ratedPower", "peakPower", "transmissionType",
            "publicTime", "abandonTime", "reportType", "runingRange"]
KEEP_NEW = ["oversrasName", "usualName", "vehicleModel", "engineModel", "displacement", "maximumNetPower",
            "driveMotorPeakPower", "transmissionType", "drivingType", "energyType", "activationDate", "abandonTime",
            "drivingRange"]
_last = [0.0]


def ask(endpoint, body):
    key = endpoint + json.dumps(body, ensure_ascii=False, sort_keys=True)
    path = os.path.join(CACHE, hashlib.md5(key.encode()).hexdigest()[:16] + ".json")
    os.makedirs(CACHE, exist_ok=True)
    if os.path.exists(path):
        cached = json.load(open(path, encoding="utf8"))
        if cached.get("key") == key:
            return cached["reply"]
    wait = 2 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    out = subprocess.run(["curl", "-s", "--max-time", "60", "-A", UA, "-X", "POST", "-H", "Content-Type: application/json;charset=UTF-8",
                          "-H", f"Referer: {PAGE}", "-d", json.dumps(body, ensure_ascii=False), API + endpoint], capture_output=True).stdout
    _last[0] = time.time()
    try:
        reply = json.loads(out)["info"]
    except (ValueError, KeyError, TypeError):
        return {"list": [], "totalSize": 0}
    json.dump({"key": key, "reply": reply}, open(path, "w", encoding="utf8"), ensure_ascii=False)
    return reply


def every(endpoint, name):
    rows, page = [], 1
    while True:
        reply = ask(endpoint, {"currentPage": page, "pageSize": 200, "usualName": name})
        rows += reply.get("list") or []
        if page * 200 >= int(reply.get("totalSize") or 0) or page >= 15:
            return rows
        page += 1


def names():
    out = []
    if os.path.exists(WIKI):
        for row in json.load(open(WIKI, encoding="utf8"))["rows"]:
            for part in row.get("miit_names") or [row.get("native_name") or ""]:
                part = part.split("(")[0].split("（")[0].strip()
                if part and part not in out:
                    out.append(part)
    return out


def main():
    old, new = {}, {}
    for name in names():
        for r in every("queryList", name):
            rec = {k: r.get(k) for k in KEEP_OLD if r.get(k) not in (None, "")}
            old[(rec.get("vehicleNumber"), rec.get("publicTime"), rec.get("usualName"))] = rec
        exact = sorted({r["usualName"] for r in old.values() if name in (r.get("usualName") or "")})
        for usual in exact or [name]:
            for r in every("queryNewList", usual):
                rec = {k: r.get(k) for k in KEEP_NEW if r.get(k) not in (None, "")}
                new[(rec.get("vehicleModel"), rec.get("activationDate"), rec.get("usualName"), rec.get("engineModel"))] = rec
        print(f"{name}: old {sum(1 for r in old.values() if name in (r.get('usualName') or ''))}, "
              f"new {sum(1 for r in new.values() if name in (r.get('usualName') or ''))}", flush=True)
    json.dump({"note": "MIIT 中国汽车能源消耗量查询 (yhgscx.miit.gov.cn), public search service; fuel consumption not kept",
               "source": PAGE, "old": list(old.values()), "new": list(new.values())},
              open(OUT, "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print(f"old {len(old)}, new {len(new)} -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
