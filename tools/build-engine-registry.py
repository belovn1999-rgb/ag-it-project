#!/usr/bin/env python3
"""Моторы больше 2 000 см³ по реестру регистраций ЕС → data/engine-registry.json (платформа: resources/data/portals/engine-registry.json).

Зачем: в объявлении есть мощность, но нет объёма, а в справочнике мотора такой мощности в этот год нет. Если по реестру машина этой
модели, топлива и мощности в этот год бывает только с мотором больше 2 000 см³, акциз считается по нему.

Строка: [топливо p|d, кВт, см³ (наибольший), с года, по год, стран «гибрид», стран «обычный»].
Годы, в которые та же мощность есть и у мотора до 2 000 см³, пропущены, соседние годы тоже: одна поздняя
запись старого мотора (A6 2.7 TDI 2022 года) не спорит с выпускаемым. Запуск: python3 tools/build-engine-registry.py
"""
import collections, json, pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / 'data'
MIN_COUNTRIES = 4  # одна-три страны — чаще ошибка записи

groups = collections.defaultdict(lambda: collections.defaultdict(list))
for make, model, fuel, cc, kw, years, countries in json.loads((DATA / 'eea-registrations.json').read_text(encoding='utf-8'))['rows']:
    if fuel not in ('p', 'd', 'p_h', 'd_h') or countries < 2:
        continue
    for year in years:
        groups[(make, model.replace('Klasa ', '').replace('Seria ', ''), fuel[0], kw)][year].append((cc, fuel.endswith('_h'), countries))

small = collections.defaultdict(set)
for (make, model, fuel, kw), by_year in groups.items():
    for year, rows in by_year.items():
        if min(r[0] for r in rows) <= 2000:
            small[(make, model, fuel)].add((kw, year))

out = {}
for (make, model, fuel, kw), by_year in sorted(groups.items()):
    segment = None
    for year in sorted(by_year):
        rows = by_year[year]
        near = small[(make, model, fuel)]
        if any((kw, year + y) in near for y in (-1, 0, 1)) or max(r[2] for r in rows) < MIN_COUNTRIES:
            continue
        # Ставка меняется на 3 500 см³: объём берётся у мотора, который записан в большем числе стран.
        cc = max(rows, key=lambda r: (r[2], r[0]))[0]
        row = [fuel, kw, cc, year, year, max([r[2] for r in rows if r[1]] or [0]), max([r[2] for r in rows if not r[1]] or [0])]
        if segment and segment[2] == cc and segment[5:] == row[5:] and year - segment[4] <= 1:
            segment[4] = year
        else:
            segment = row
            out.setdefault(make, {}).setdefault(model, []).append(segment)

lines = []
for make, models in out.items():
    body = ',\n'.join('  ' + json.dumps(m, ensure_ascii=False) + ': ' + json.dumps(r, separators=(',', ':')) for m, r in models.items())
    lines.append(' ' + json.dumps(make, ensure_ascii=False) + ': {\n' + body + '\n }')
(DATA / 'engine-registry.json').write_text('{\n' + ',\n'.join(lines) + '\n}\n', encoding='utf-8')
print(sum(len(r) for m in out.values() for r in m.values()), 'строк')
