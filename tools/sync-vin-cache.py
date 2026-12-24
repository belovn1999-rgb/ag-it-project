#!/usr/bin/env python3
"""Fill the local cache of the VIN Check price lists and option tables (B61-ASIA, docs/MODEL-ASIA.md) from the
platform repository: main plus every branch of the «техника» chat (vin-asia*, asia-*), 2026-12-24.

The branches merge into one another, so a file can be in several of them at different versions. For every file the
version is taken from the branch whose last commit touching that file is the newest (main counts as a branch too).
Only reads the platform repository (git fetch, git show); writes only the cache folder.

    python3 tools/sync-vin-cache.py korea     -> ~/.cache/autogood/vin-korea/korea
    python3 tools/sync-vin-cache.py china-cn  -> ~/.cache/autogood/vin-china/china-cn
"""
import os
import shutil
import subprocess
import sys

PLATFORM = os.path.expanduser("~/cloude/mantexlab-tools")
BASE = "platform/resources/data/vin-options"
CACHE = {"korea": os.path.expanduser("~/.cache/autogood/vin-korea/korea"),
         "china-cn": os.path.expanduser("~/.cache/autogood/vin-china/china-cn")}


def git(*args):
    return subprocess.run(["git", "-C", PLATFORM, *args], capture_output=True, text=True, check=True).stdout


def main():
    area = sys.argv[1] if len(sys.argv) > 1 else "korea"
    path = f"{BASE}/{area}"
    git("fetch", "-q", "origin")
    branches = ["origin/main"] + [b for b in git("branch", "-r", "--format=%(refname:short)").split()
                                  if b.startswith(("origin/vin-asia", "origin/asia-"))]
    best = {}  # file -> (time, branch)
    for branch in branches:
        files = [f for f in git("ls-tree", "-r", "--name-only", branch, "--", path).split() if f.endswith(".json")]
        if not files:
            continue
        # The newest commit time per file on this branch, in one pass over the log.
        seen = {}
        stamp = None
        for line in git("log", "--format=@%ct", "--name-only", branch, "--", path).splitlines():
            if line.startswith("@"):
                stamp = int(line[1:])
            elif line and line not in seen:
                seen[line] = stamp
        for f in files:
            t = seen.get(f, 0)
            if f not in best or t > best[f][0]:
                best[f] = (t, branch)
    target = CACHE[area]
    new = target + ".new"
    shutil.rmtree(new, ignore_errors=True)
    for f, (_, branch) in sorted(best.items()):
        out = os.path.join(new, os.path.relpath(f, path))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf8") as fh:
            fh.write(git("show", f"{branch}:{f}"))
    shutil.rmtree(target + ".prev", ignore_errors=True)
    if os.path.exists(target):
        os.rename(target, target + ".prev")
    os.rename(new, target)
    used = sorted({b for _, b in best.values()})
    heads = " + ".join(f"{b.replace('origin/', '')} {git('rev-parse', '--short=8', b).strip()}" for b in used)
    with open(os.path.join(target, "COMMIT"), "w") as fh:
        fh.write(heads + "\n")
    print(f"{len(best)} files from {heads} -> {target}")


if __name__ == "__main__":
    main()
