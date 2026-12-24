#!/usr/bin/env python3
"""Держит индекс мозга коротким: docs/PROJECT_BRAIN.md грузится целиком в каждый чат.

--archive  переносит в docs/archive/PROJECT_BRAIN-journal.md всё, кроме 30 самых новых записей
--check    ошибка, если файл больше предела (--max-kb, по умолчанию 100)
--staged   вместе с --check: проверить версию, подготовленную к коммиту
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAIN = ROOT / "docs/PROJECT_BRAIN.md"
ARCHIVE = ROOT / "docs/archive/PROJECT_BRAIN-journal.md"
HEADING = "## 8. Журнал"
KEEP = 30


def is_entry(line):
    return line.startswith("- 20") and line[4:6].isdigit()


def archive():
    lines = BRAIN.read_text(encoding="utf-8").splitlines()
    start = lines.index(HEADING) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    section = lines[start:end]
    entries = [line for line in section if is_entry(line)]
    # Дата новее — выше; внутри дня порядок файла (новые сверху) сохраняется.
    newest = sorted(range(len(entries)), key=lambda i: entries[i][2:12], reverse=True)
    kept = set(newest[:KEEP])
    moved = [line for i, line in enumerate(entries) if i not in kept]
    if not moved:
        print("Переносить нечего.")
        return
    other = [line for line in section if line.strip() and not is_entry(line)]
    body = [""] + other + [""] + [entries[i] for i in newest[:KEEP]] + [""]
    old = ARCHIVE.read_text(encoding="utf-8").splitlines()
    first = next(i for i, line in enumerate(old) if is_entry(line))
    known = set(old)
    ARCHIVE.write_text("\n".join(old[:first] + [m for m in moved if m not in known] + old[first:]) + "\n", encoding="utf-8")
    BRAIN.write_text("\n".join(lines[:start] + body + lines[end:]).rstrip("\n") + "\n", encoding="utf-8")
    print(f"Перенесено записей: {len(moved)}. Размер индекса: {BRAIN.stat().st_size // 1024} КБ.")


def check(max_kb, staged):
    if staged:
        size = len(subprocess.run(["git", "show", ":docs/PROJECT_BRAIN.md"], cwd=ROOT, capture_output=True, check=True).stdout)
    else:
        size = BRAIN.stat().st_size
    if size > max_kb * 1024:
        print(
            f"docs/PROJECT_BRAIN.md — {size // 1024} КБ, предел {max_kb} КБ: он грузится в каждый чат.\n"
            "Выполни: python3 scripts/brain-journal.py --archive, затем git add docs/PROJECT_BRAIN.md "
            "docs/archive/PROJECT_BRAIN-journal.md и повтори коммит. Записи не удаляются, они уходят в архив.",
            file=sys.stderr,
        )
        return 1
    print(f"Размер индекса мозга в норме: {size // 1024} КБ из {max_kb}.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--max-kb", type=int, default=100)
    args = parser.parse_args()
    if args.archive:
        archive()
    if args.check:
        sys.exit(check(args.max_kb, args.staged))
