# Справочник моделей — насколько подтверждены данные

Сгенерировано `tools/confirm.py` (2026-12-08) из `data/model-engines.csv`. Этап B61 п. 16 (`docs/PROJECT-MODELS.md`). **Подтверждено** — два независимых источника согласны (решение владельца 23.10): autocentrum.pl, ultimatespecs.com, каталог ADAC, Википедия, реестр ЕС новых машин (EEA), реестр США (EPA). **Одна база** — значение есть только в одном источнике. **Правило** — электро и гибрид всегда с автоматом, модель только 4x4. **Вывод** — значение вычислено («механика, раз есть такая же с автоматом», «привод как у модели»). На странице пока ничего не меняется.

Версий в таблице: 26549.

| Поле | Подтверждено | Одна база | Правило | Вывод | Нет |
|---|---:|---:|---:|---:|---:|
| мотор | 24864 (94 %) | 1597 (6 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| годы | 24647 (93 %) | 1729 (7 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) |
| фаза | 23325 (88 %) | 2126 (8 %) | 0 (0 %) | 28 (0 %) | 1070 (4 %) |
| коробка | 23596 (89 %) | 2615 (10 %) | 48 (0 %) | 26 (0 %) | 259 (1 %) |
| привод | 22622 (85 %) | 3020 (11 %) | 0 (0 %) | 162 (1 %) | 648 (2 %) |

**Фаза (дорест / рест)** подробно — источники года рестайлинга или «без рестайлинга»:

| Чем подтверждено | Версий |
|---|---:|
| adac + autocentrum + ultimatespecs | 8042 |
| adac + autocentrum | 5015 |
| adac + autocentrum (без рестайлинга) | 2192 |
| adac + Википедия (год есть, версии не разделены) | 2114 |
| autocentrum + Википедия | 1607 |
| adac + autocentrum (год есть, версии не разделены) | 1543 |
| нет данных о рестайлинге | 1070 |
| adac (без рестайлинга) | 870 |
| Википедия + пресса (год есть, версии не разделены) | 534 |
| adac + ultimatespecs | 469 |
| Википедия (год есть, версии не разделены) | 469 |
| autocentrum | 465 |
| autocentrum + ultimatespecs | 376 |
| adac + Википедия | 336 |
| adac + ultimatespecs + Википедия (год есть, версии не разделены) | 329 |
| adac + autocentrum + Википедия (без рестайлинга) | 192 |
| autocentrum + Википедия (год есть, версии не разделены) | 164 |
| adac (год есть, версии не разделены) | 150 |
| Википедия + производитель (год есть, версии не разделены) | 125 |
| adac | 110 |
| ultimatespecs + Википедия (год есть, версии не разделены) | 100 |
| autocentrum + Википедия (без рестайлинга) | 99 |
| autocentrum (год есть, версии не разделены) | 33 |
| adac + ultimatespecs (год есть, версии не разделены) | 30 |
| ultimatespecs | 29 |
| вывод: год рестайлинга без источника | 28 |
| adac + Википедия (без рестайлинга) | 22 |
| autocentrum + пресса | 13 |
| autocentrum + производитель | 9 |
| adac + пресса (год есть, версии не разделены) | 5 |
| adac + пресса | 5 |
| ultimatespecs + производитель | 2 |
| adac + autocentrum + ultimatespecs + Википедия (год есть, версии не разделены) | 2 |

## Каталог ADAC (этап 17)

Версий, у которых в ADAC (рынок Германии, данные производителя) нашлась та же версия — тот же вид топлива, мощность ± 3 л. с., объём ± 0,1 л, в продаже в те же годы: **19114 (72 %)**; пара — в колонке «ADAC: версия» (`data/model-engines.csv`). Страницы поколений — `data/adac-versions.json` (`tools/collect-adac-versions.py`).

## Нет в Польше и Германии (этап 20)

Поколения только с ultimatespecs у моделей, которые autocentrum (Польша) или ADAC (Германия) знают, и поколения «вне ЕС»: **30 (0 %)** версий (колонка «Рынок»). Отдельную редкую версию, которой нет в обоих (Golf GTI Clubsport 2024, RS3 Performance Edition), так не помечаем — она «одна база». В таблице остаются; на странице и платформе их моторы не считаются существующими — уходят под черту обычным шрифтом (решение владельца 23.10).

| Марка | Версий | Например |
|---|---:|---|
| Toyota | 17 | Camry XV50 (вне ЕС): Camry 2.5; Camry XV50 (вне ЕС): Camry 2.5 Automatic; Camry XV50 (вне ЕС): Camry 2.5 SE; Camry XV50 (вне ЕС): Camry 2.5 SE Automatic; Camry  |
| Genesis | 13 | G80 G80 (DH): G80 G80 3.3 G80 3.3T; G80 G80 (DH): G80 G80 3.3 G80 3.3T HTRAC AWD; G80 G80 (DH): G80 G80 5.0 G80 5.0; G80 G80 (DH): G80 G80 5.0 G80 5.0 HTRAC AWD |

## Исправлено по ADAC

Наше значение коробки или привода было только выведено (по названию, соседней версии, правилу), а все версии ADAC с тем же мотором называют одно другое — ставится значение ADAC (решение владельца 29.10): **130** версий, прежнее значение — в колонке «ADAC: исправлено», «откуда» — «ADAC: все версии мотора». С 06.11 (решение владельца) — и там, где наше называет один источник, а в поколении такое значение больше нигде не подтверждено (не больше 3 версий, название его не говорит): Audi A1 «задний», BMW X5 E70 «механика». ADAC — рынок Германии.

| Марка · модель · поколение | Что | Было | Стало | Версий | Например |
|---|---|---|---|---:|---|
| Audi A3 8V | привод | передний | полный | 17 | A3 2.0 TFSI 190HP |
| BMW X3 E83 | привод | задний | полный | 11 | E83 X3 2.5si |
| BMW Seria 5 F10 | коробка | механика | автомат | 9 | F10 550i |
| Mercedes-Benz CLA C178 | привод | передний | задний | 5 | CLA Coupe 200 EQ |
| Audi A3 8V | коробка | механика | автомат | 4 | A3 2.0 TFSI 190HP |
| BMW X6 E71 | коробка | механика | автомат | 4 | X6 Crossover xDrive35i |
| Kia Rio Rio III | привод | полный | передний | 4 | Rio Hatchback 3d 1.4 DOHC CVVT |
| Seat Leon Leon III | привод | задний | передний | 4 | Leon SC 1.2 TSI |
| BMW X5 E70 | коробка | механика | автомат | 4 | X5 SUV xDrive35i |
| Audi Q3 F3 | коробка | механика | автомат | 3 | Q3 40 TFSI Quattro |
| BMW Seria 4 G22 | коробка | механика | автомат | 3 | 420i Gran Coupe |
| Mercedes-Benz Sprinter Sprinter III | привод | передний | задний | 3 | Sprinter Furgon 516 CDI |
| MG MG4 MG4 I | привод | передний | задний | 3 | MG4 I 51kWh |
| Volvo S60 S60 II | привод | полный | передний | 3 | S60 Sedan 1.5 T3 DRIVE-E |
| Mercedes-Benz GLC X253 | привод | задний | полный | 2 | GLC 200 d |
| Volvo S60 S60 III | привод | передний | полный | 2 | S60 T8 Polestar Engineered |
| Audi A1 A1 I | привод | задний | передний | 2 | A1 Sportback 5d 1.6 TDI |
| BMW i3 G28 | привод | передний | задний | 2 | i3 Hatchback i3 Elektryczny |
| Mercedes-Benz SLK R172 | привод | полный | задний | 2 | SLK Roadster 200 |
| Subaru XV XV II | коробка | механика | автомат | 2 | XV Crossover 1.6 i |
| Audi A6 C7 | привод | передний | полный | 2 | A6 Avant 3.0 TFSI |
| Volvo V40 V40 II | привод | полный | передний | 2 | V40 Hatchback 1.6 T3 |
| Volvo V60 V60 I | привод | задний | передний | 2 | V60 Kombi 2.0 D2 DRIVE-E |
| Volvo V60 V60 I | привод | полный | передний | 2 | V60 Kombi 2.0 D4 DRIVE-E |
| Audi A5 F5 | коробка | механика | автомат | 1 | A5 Coupe 50 TDI quattro |
| Audi Q7 4L | коробка | механика | автомат | 1 | Q7 3.6 FSI Quattro |
| BMW X3 F25 | коробка | механика | автомат | 1 | F25 X3 xDrive35i |
| Mercedes-Benz GLC X253 Coupé (C253) | привод | задний | полный | 1 | GLC Coupe 200 d |
| Mercedes-Benz GLE V167 | коробка | механика | автомат | 1 | GLE 450 4MATIC |
| Volvo V60 V60 II | привод | передний | полный | 1 | V60 T8 Polestar Engineered |
| Volvo XC90 XC90 I | коробка | механика | автомат | 1 | XC90 D5 |
| Audi A8 D3 | коробка | механика | автомат | 1 | A8 Sedan 3.2 i V6 24V FSI quattro |
| Ford Fusion Fusion I | коробка | автомат | механика | 1 | Fusion I 1.4 Duratorq TDCi |
| Ford Ranger Ranger V | привод | передний | полный | 1 | Ranger Podwójna kabina 2019 2.0 EcoBlue |
| Mercedes-Benz GLA GLA I | привод | задний | передний | 1 | GLA Off-roader 1.6 200 |
| Renault Espace Espace IV | привод | задний | передний | 1 | Espace Van 2.0 dCi |
| Renault Kangoo Kangoo II | привод | полный | передний | 1 | Kangoo Mikrovan 1.5 dCi |
| Toyota Verso Verso | привод | полный | передний | 1 | Verso Minivan 1.8 Valvematic |
| Volvo ES90 ES90 I | привод | передний | задний | 1 | ES90 I Single Motor 88kWh |
| Volkswagen Phaeton Phaeton I | коробка | механика | автомат | 1 | Phaeton I 3.2 V6 |
| Kia Ceed Ceed II | привод | полный | передний | 1 | Ceed Hatchback 5d 1.0 T-GDI |
| Hyundai H-1 H-1 II | привод | передний | задний | 1 | H-1 Wagon 2.5 CRDi |
| Seat Ibiza Ibiza IV | привод | задний | передний | 1 | Ibiza SportCoupe 1.4 TSI |
| Cupra Leon Leon II | привод | полный | передний | 1 | Leon Sportstourer 2.0 TDI |
| Mazda CX-7 CX-7 | привод | передний | полный | 1 | CX-7 SUV 2.2 MZR-CD |
| Mazda CX-7 CX-7 | коробка | автомат | механика | 1 | CX-7 SUV 2.3 |
| Nissan GT-R GT-R | коробка | механика | автомат | 1 | GT-R Coupe 3.8 |
| Nissan Primastar Primastar I | коробка | автомат | механика | 1 | Primastar I 2.0 dCi |
| Land Rover Range Rover Sport Range Rover Sport I | коробка | механика | автомат | 1 | Range Rover Sport I 3.0 TDV6 |
| Porsche Cayenne Cayenne II | привод | задний | полный | 1 | Cayenne SUV 4.8 S V8 |
| Mitsubishi L200 L200 IV | привод | передний | полный | 1 | L200 Double Cab 2.5 DOHC |
| Chevrolet Captiva Captiva I | привод | передний | полный | 1 | Captiva I 3.2 L |
| Smart ForTwo ForTwo II | привод | передний | задний | 1 | ForTwo Coupe 1.0 |
| Infiniti M M III | привод | полный | задний | 1 | M III 3.0 d V6 |
| Isuzu D-Max D-Max III | привод | передний | задний | 1 | D-Max Single Cab 1.9 ddi |
| BMW X3 G01 | коробка | механика | автомат | 1 | X3 SUV 2.0 20d |
| Ford C-Max Mk2 | привод | задний | передний | 1 | C-Max Grand C-MAX 1.6 TDCi |
| Ford S-Max Mk2 | привод | задний | передний | 1 | S-Max I 2.0 EcoBlue |
| Renault Megane Mégane IV | привод | задний | передний | 1 | Megane Hatchback 5d 1.3 TCe 140 FAP |
| Volvo V40 V40 II | привод | задний | передний | 1 | V40 Hatchback 1.6 T2 |
| Volvo XC60 XC60 I | привод | полный | передний | 1 | XC60 SUV 2.0 T5 |

## ADAC говорит другое (проверить)

Коробка или привод версии не подтверждены вторым источником, а все прочитанные версии ADAC с тем же мотором (страницы версий, `data/adac-details.json`) называют другое: **393 (1 %)** версий, колонка «ADAC: другое». Наше значение называет один источник — это бывает его ошибка, разница рынков (ADAC — Германия) или версия, которой ADAC не перечисляет; сами не меняются.

| Марка · модель · поколение | Что | У нас | У ADAC | Версий ADAC | Наших версий | Откуда наше | Например |
|---|---|---|---|---:|---:|---|---|
| Volkswagen Golf Golf VI | привод | полный | передний | 54 | 1 | одна база: autocentrum | Golf Variant 1.6 TDI-CR DPF |
| Mercedes-Benz Klasa V W447 | коробка | механика | автомат | 53 | 1 | одна база: autocentrum | Klasa V Ekstra Długi 250 BlueTEC |
| Volkswagen Polo Polo V | привод | полный | передний | 48 | 14 | одна база: autocentrum | Polo Hatchback 3d 1.2 TSI |
| Mercedes-Benz Sprinter Sprinter III | привод | полный | задний | 30 | 13 | одна база: autocentrum | Sprinter Furgon 2.1 316 CDI |
| Skoda Fabia Fabia II | привод | полный | передний | 24 | 2 | одна база: ultimatespecs | Fabia Combi Scout 1.2 TSI 105HP |
| Opel Movano Movano III | привод | задний | передний | 24 | 2 | одна база: autocentrum | Movano Furgon L3H2 RWD SRW-DRW 2.3 CDTI |
| Ssangyong Rexton Rexton IV | привод | передний | полный / задний | 24 | 2 | одна база: autocentrum | Rexton SUV 2.2 Diesel |
| Skoda Yeti Yeti | привод | полный | передний | 24 | 1 | одна база: autocentrum | Yeti Outdoor 1.4 TSI |
| Opel Astra Astra K | коробка | автомат | механика | 24 | 1 | одна база: autocentrum | Astra Hatchback 5d 1.4 Turbo |
| Skoda Octavia Octavia II | привод | полный | передний | 23 | 16 | одна база: autocentrum | Octavia Kombi 1.8 TSI |
| Ford Fiesta Mk7 | коробка | автомат | механика | 23 | 2 | одна база: autocentrum | Fiesta Hatchback 5d 1.0 EcoBoost |
| Volvo V40 V40 II | привод | полный | передний | 22 | 32 | одна база: ultimatespecs | V40 Cross Country D3 Kinetic |
| Volvo V60 V60 I | привод | полный | передний | 20 | 4 | одна база: autocentrum | V60 Cross Country 2.0 T5 |
| Opel Mokka Mokka I | коробка | автомат | механика | 20 | 1 | одна база: autocentrum | Mokka X 1.6 CDTI Ecotec |
| Renault Twingo Twingo III | привод | передний | задний | 19 | 4 | одна база: autocentrum | Twingo GT 0.9 tce |
| Toyota Yaris XP21 | привод | полный | передний | 19 | 3 | одна база: autocentrum | Yaris Cross 1.5 Hybrid Dynamic Force |
| Renault Clio Clio III | коробка | автомат | механика | 18 | 2 | одна база: ultimatespecs | Clio  1.5 dCi 85HP Exception eco2 Automa |
| Volkswagen Sharan Sharan I | коробка | автомат | механика | 18 | 1 | одна база: autocentrum | Sharan I 2.0 i |
| Skoda Rapid Rapid II | коробка | механика | автомат | 16 | 3 | одна база: autocentrum | Rapid Spaceback 1.4 TSI |
| Mercedes-Benz Klasa C W204 | привод | полный | задний | 16 | 3 | одна база: autocentrum | Klasa C Coupe 250 BlueEFFICIENCY |
| Subaru Legacy Legacy V | коробка | автомат | автомат | 15 | 2 | ручная проверка | Legacy Sedan 2.5 i |
| Ford C-Max Mk2 | коробка | автомат | механика | 15 | 1 | одна база: autocentrum | C-Max Minivan 1.6 TDCi |
| Toyota Auris E15 | коробка | автомат | механика | 15 | 1 | одна база: autocentrum | Auris Hatchback 2.0 D-4D |
| Skoda Octavia Octavia III | привод | полный | передний | 14 | 4 | одна база: autocentrum | Octavia Liftback 1.6 TDI |
| Ford Focus Mk2 | коробка | автомат | механика | 14 | 2 | одна база: ultimatespecs | Focus 1.6 TDCi 109HP CVT Ghia Sedan |
| Seat Alhambra Alhambra II | привод | полный | передний | 14 | 1 | одна база: autocentrum | Alhambra Van 2.0 TDI |
| Skoda Roomster Roomster | коробка | автомат | механика | 13 | 1 | одна база: autocentrum | Roomster Mikrovan 1.6 TDI CR DPF |
| Toyota RAV 4 XA40 | привод | передний | полный | 13 | 1 | одна база: autocentrum | RAV 4 MPV 2.0 Valvematic |
| Suzuki Vitara Vitara III | коробка | механика | автомат | 12 | 4 | одна база: autocentrum | Vitara SUV 2024 1.5 Strong Hybrid |
| Audi A4 B8 | привод | передний | полный | 12 | 1 | одна база: autocentrum | A4 Limousine 3.0 TDI |
| Volvo XC40 XC40 I | привод | полный | передний | 11 | 10 | одна база: ultimatespecs | XC40 T2 |
| Renault Megane Mégane III | коробка | автомат | механика | 11 | 6 | одна база: autocentrum | Megane Hatchback 1.6 16v |
| Smart ForTwo ForTwo II | коробка | механика | автомат | 11 | 2 | одна база: autocentrum | ForTwo Cabrio 1.0 mhd |
| Opel Insignia Insignia II | привод | полный | передний | 11 | 1 | одна база: autocentrum | Insignia Country Tourer 1.5 Turbo |
| Mercedes-Benz Klasa C W204 | коробка | механика | автомат | 11 | 1 | одна база: autocentrum | Klasa C Limuzyna 3.0 350 CDI BlueEFFICIE |
| Volvo XC60 XC60 I | привод | передний | передний | 10 | 8 | ручная проверка | XC60 D3 Kinetic |
| Nissan Qashqai Qashqai I | коробка | автомат | механика | 10 | 4 | одна база: autocentrum | Qashqai Crossover 1.6 |
| Opel Combo Combo D | коробка | механика | автомат | 10 | 1 | одна база: autocentrum | Combo Tour 1.6 CDTI |
| Fiat Punto Punto 2012 | коробка | автомат | механика | 10 | 1 | одна база: autocentrum | Punto Hatchback 5d 0.9 TwinAir 8v |
| BMW X1 U11 | привод | полный | передний | 10 | 1 | одна база: autocentrum | X1 Crossover 2.0 20d |
| Ford Mondeo Mk4 | коробка | автомат | механика | 10 | 1 | одна база: autocentrum | Mondeo Kombi 1.6 EcoBoost |
| Mercedes-Benz CLA C118 | коробка | механика | автомат | 10 | 1 | одна база: autocentrum | CLA Coupe 2.0 200d |
| Volvo S80 S80 II | коробка | автомат | механика | 9 | 1 | одна база: autocentrum | S80 Sedan 2.0 F |
| Volvo V90 V90 II | привод | полный | передний | 9 | 1 | одна база: autocentrum | V90 Kombi 2.0 D3 |
| Volvo XC60 XC60 I | коробка | механика | автомат | 9 | 1 | одна база: autocentrum | XC60 SUV 2.0 T5 DRIVE-E |
| Ford Kuga Mk2 | коробка | автомат | механика | 8 | 5 | одна база: autocentrum | Kuga 2.0 TDCi 120HP 4x2 Titanium |
| Renault Trafic Trafic III | коробка | автомат | механика | 8 | 3 | одна база: ultimatespecs | Trafic dCi 115 Black Edition LWB Quicksh |
| Alfa Romeo Giulia Giulia II | коробка | механика | автомат | 8 | 2 | одна база: autocentrum | Giulia Sedan 2.2 JtdM-2 |
| BMW Seria 5 E60 | привод | полный | задний | 8 | 2 | одна база: autocentrum | Seria 5 Sedan 535i |
| Opel Corsa Corsa D | коробка | автомат | механика | 8 | 1 | одна база: autocentrum | Corsa Hatchback 3d 1.7 CDTI ECOTEC |
| Ford Mondeo Mk5 | коробка | механика | автомат | 7 | 3 | одна база: autocentrum | Mondeo Sedan 2.0 EcoBlue |
| Volkswagen Caddy Caddy III | коробка | автомат | механика | 7 | 2 | одна база: autocentrum | Caddy Kombi Maxi 2.0 TDI |
| Seat Ibiza Ibiza IV | коробка | автомат | механика | 7 | 2 | одна база: autocentrum | Ibiza Hatchback 5d 1.0 MPI |
| Mazda Mazda 2 Mazda 2 II | коробка | автомат | механика | 7 | 2 | одна база: autocentrum | Mazda 2 Hatchback 5d 1.3 MZR |
| Audi A3 8V | привод | полный | передний | 7 | 2 | одна база: autocentrum | A3 Sportback 5d 1.6 TDI clean diesel |
| Volvo EX30 EX30 I | привод | задний | полный | 7 | 1 | одна база: autocentrum | EX30 I 69kWh Twin |
| KGM Rexton Rexton IV | привод | передний | полный | 7 | 1 | одна база: autocentrum | Rexton SUV 2.2 diesel |
| Genesis GV80 GV80 | привод | задний | полный | 7 | 1 | одна база: ultimatespecs | GV80 GV80 2.5 GV80 2.5T RWD |
| Peugeot 2008 2008 I | коробка | автомат | механика | 7 | 1 | одна база: autocentrum | 2008 SUV 1.6 BlueHDi |
| Toyota RAV 4 XA50 | коробка | автомат | механика | 7 | 1 | одна база: autocentrum | RAV 4 SUV 2.0 Dual VVT-iE |
| Volvo S60 S60 II | привод | полный | передний | 7 | 1 | одна база: autocentrum | S60 Cross Country 2.0 T5 |
| Seat Leon Leon III | привод | полный | передний | 6 | 5 | одна база: autocentrum | Leon X-Perience 1.8 TSI |
| Skoda Superb Superb II | коробка | автомат | механика | 6 | 3 | одна база: autocentrum | Superb Sedan 1.6 TDI CR DPF |
| Audi A4 B9 | коробка | механика | автомат | 6 | 2 | одна база: autocentrum | A4 Allroad 40 TDI quattro |
| Renault Clio Clio III | коробка | механика | автомат | 6 | 2 | одна база: autocentrum | Clio  1.6 16v Luxe Privilege |
| Skoda Yeti Yeti | коробка | автомат | механика | 6 | 2 | одна база: autocentrum | Yeti Minivan 1.8 TSI |
| Seat Alhambra Alhambra I | коробка | автомат | механика | 6 | 2 | одна база: autocentrum | Alhambra Minivan 2.0 i |
| Mercedes-Benz CLA C178 | привод | задний | полный / передний | 6 | 2 | одна база: autocentrum | CLA Saloon 1.5 200 Mild Hybrid |
| Peugeot 308 308 I | коробка | автомат | механика | 6 | 2 | одна база: autocentrum | 308 SW 2.0 HDi FAP |
| Volkswagen Arteon Arteon | коробка | механика | автомат | 6 | 1 | одна база: autocentrum | Arteon Fastback 2.0 TDI |
| Opel Insignia Insignia I | коробка | автомат | механика | 6 | 1 | одна база: autocentrum | Insignia Sedan 2.0 CDTI ECOTEC |
| Alfa Romeo Giulia Giulia II | привод | задний | полный | 6 | 1 | одна база: autocentrum | Giulia Sedan 2.0 Turbo |
| Chevrolet Epica Epica I | коробка | автомат | механика | 6 | 1 | одна база: autocentrum | Epica I 2.0 24v |
| Ssangyong Rexton Rexton IV | привод | передний | полный | 6 | 1 | одна база: autocentrum | Rexton SUV 2.2 diesel |
| Audi A4 B8 | коробка | автомат | механика | 6 | 1 | одна база: autocentrum | A4 Limousine 2.0 TDI |
| Mercedes-Benz Klasa E W212 | коробка | механика | автомат | 6 | 1 | одна база: autocentrum | Klasa E Limuzyna 200 NGT BlueEFFICIENCY |
| Volvo V40 V40 II | коробка | механика | автомат | 6 | 1 | одна база: autocentrum | V40 Hatchback 2.5 T5 |
| Volvo XC60 XC60 I | привод | полный | передний | 6 | 1 | одна база: autocentrum | XC60 SUV 3.2 |
| Citroen SpaceTourer SpaceTourer | коробка | автомат | механика | 5 | 7 | одна база: autocentrum | SpaceTourer Van M 1.5 BlueHDi |
| Volkswagen Passat B6 | привод | передний | полный | 5 | 6 | подтверждено: EPA + autocentrum | Passat Advance 2.0 FSI 150HP Variant |
| … ещё 99 | | | | | | | |

## Официальные реестры (этап 27)

**EEA** — реестр ЕС новых легковых машин (CO2 monitoring, 2010–2025): каждая машина, зарегистрированная новой в стране ЕС, с маркой, названием, топливом, см³ и кВт (`data/eea-registrations.json`, `tools/eea_import.py`; строка одной страны и одного года не берётся — это ошибки ввода). Мотор версии есть в реестре в её годы (см³ ± 30, кВт ± 2): **22287 (84 %)** версий; такая версия продавалась в ЕС и с пометки «нет в Польше и Германии» снимается.

**EPA** — реестр США (fueleconomy.gov, все версии с 2000 года): коробка и привод (`data/epa-vehicles.json`, `tools/epa_import.py`). Подтверждает, только когда все версии США той модели, объёма, топлива и лет говорят одно и то же — наше; другое значение США ошибкой не считается (в США продают меньше вариантов: A3 1.8 TFSI там только автомат). Коробка: **3460 (13 %)**, привод: **2729 (10 %)** версий. На исправления по ADAC EPA не влияет.

**ADEME** — реестр Франции (ADEME, выпуски 2010–2015 и нынешний рынок; Licence Ouverte / Etalab; `data/ademe-vehicles.json`, `tools/ademe_import.py`): коробка подтверждается, когда все версии реестра той модели, топлива, кВт ± 2 и объёма в годы версии называют одну коробку — нашу; полный привод — когда его называют все описания; передний — когда описания модели где-то называют полный, а у этого мотора — нигде, и ни одна версия поколения у нас не заднеприводная, и другие базы не знают у мотора полного. Коробка: **4774 (18 %)**, привод: **4938 (19 %)** версий.

Коробка: у нас один источник, а все версии ADEME — другая (проверить): **141** версий; больше всего — Peugeot 508 508 I (автомат, 6); Peugeot 308 308 I (механика, 5); Ford Kuga Mk2 (автомат, 4); Volkswagen Passat B6 (механика, 4); Kia Rio Rio II (автомат, 4); Fiat Punto Punto Evo (автомат, 4); Renault Megane Mégane III (автомат, 4); Mercedes-Benz Vito W639 (механика, 3); Skoda Rapid Rapid II (механика, 3); Kia Ceed Ceed I (автомат, 3); Hyundai ix35 ix35 (автомат, 3); Seat Leon Leon III (автомат, 3).

**VCA** — реестр Великобритании (VCA, выпуски 2000–2025; Open Government Licence; `data/vca-vehicles.json`, `tools/vca_import.py`; до 2019 года без мощности — мотор по см³): коробка подтверждается, когда все версии реестра той модели, топлива, кВт ± 2 и объёма в годы версии называют одну коробку — нашу; полный привод — когда его называют все описания; передний — когда описания модели где-то называют полный, а у этого мотора — нигде, и ни одна версия поколения у нас не заднеприводная, и другие базы не знают у мотора полного. Коробка: **6440 (24 %)**, привод: **8074 (30 %)** версий.

Коробка: у нас один источник, а все версии VCA — другая (проверить): **159** версий; больше всего — Volkswagen T6 (Multivan, Transporter) T5 Transporter (механика, 6); Audi A6 C6 (механика, 4); Ford Focus Mk3 (механика, 4); Volkswagen Passat B6 (механика, 4); Toyota Proace Proace II (механика, 4); Suzuki Vitara Vitara III (механика, 4); Skoda Superb Superb II (автомат, 4); Volkswagen Passat B8 (механика, 4); Audi A3 8V (механика, 3); Volkswagen T6 (Multivan, Transporter) T5 Multivan (механика, 3); Mercedes-Benz Vito W639 (механика, 3); Skoda Rapid Rapid II (механика, 3).

### США говорят другое, а наше не подтверждено (проверить)

Наше значение — один источник или вывод, а все версии США того же мотора — другое: **136** версий. Часто это разница рынков, но бывает и наша ошибка (Audi RS3 «передний» — RS3 всегда полный).

| Марка · модель · поколение | Что | У нас | В США | Версий | Например |
|---|---|---|---|---:|---|
| Audi A3 8V | коробка | механика | автомат | 21 | A3 S3 2.0 TFSI 310HP Quattro |
| Audi A3 8V | привод | полный | передний | 9 | A3 Ambiente 1.8 TFSI Quattro Sportback |
| BMW Seria 3 E90 | коробка | механика | автомат | 8 | E90 330d |
| Jeep Commander Commander I | коробка | механика | автомат | 6 | Commander I 3.7 i V6 2WD |
| Audi A6 C6 | коробка | механика | автомат | 4 | A6 3.2 FSI Quattro |
| BMW X3 E83 | привод | задний | полный | 4 | E83 X3 2.5i |
| Chevrolet Captiva Captiva II | привод | полный | передний | 4 | Captiva SUV 2.4 DOHC |
| BMW Seria 3 F30 | коробка | механика | автомат | 3 | F34 318d GT |
| Volvo XC90 XC90 I | коробка | механика | автомат | 3 | XC90 2.5T |
| Jeep Grand Cherokee Grand Cherokee III | коробка | механика | автомат | 3 | Grand Cherokee III 3.7 i V6 4WD |
| BMW Seria 5 F10 | коробка | механика | автомат | 3 | Seria 5 Touring M550d |
| Audi A5 F5 | коробка | механика | автомат | 2 | A5 Coupe 35 TFSI |
| BMW Seria 3 G20 | коробка | механика | автомат | 2 | G20 318i |
| Mercedes-Benz Klasa S W222 | привод | задний | полный | 2 | S 63 AMG Coupe |
| Volkswagen Passat B6 | коробка | механика | автомат | 2 | Passat R36 |
| Mercedes-Benz AMG GT C190 | привод | полный | задний | 2 | AMG GT Coupe 4d 4.0 63 |
| Jeep Cherokee Cherokee V | коробка | механика | автомат | 2 | Cherokee Terenowy 2.4 |
| Mini Paceman Paceman | привод | передний | полный | 2 | Paceman Hatchback 3d 1.6 |
| Alfa Romeo Giulia Giulia II | привод | полный | задний | 2 | Giulia Sedan 2023 2.9 GME Bi-Turbo |
| Chevrolet Cruze Cruze | коробка | механика | автомат | 2 | Cruze Sedan 2.0 TD |
| Subaru Impreza Impreza III | привод | передний | полный | 2 | Impreza Hatchback 2.0 i |
| Smart ForTwo ForTwo II | коробка | механика | автомат | 2 | ForTwo Cabrio 1.0 mhd |
| Genesis G90 G90 (RS4) | привод | задний | полный | 2 | G90 G90 SWB 3.5 G90 3.5T V6 e-S/C Automa |
| Toyota Camry XV40 (вне ЕС) | коробка | механика | автомат | 2 | Camry VI 3.5 i V6 VVT-i |
| Toyota Corolla E21 | привод | передний | полный | 2 | Corolla Sedan 1.6 Valvematic Dual VVT-i |
| Volkswagen Passat B8 | коробка | механика | автомат | 2 | Passat Limousine 2.0 TSI BlueMotion Tech |
| Hyundai Tucson Tucson IV | привод | передний | полный | 2 | Tucson SUV 1.6 1.6 T-GDI PHEV Select Aut |
| Audi A3 8P | коробка | механика | автомат | 1 | A3 3.2 V6 Quattro |
| Audi A6 C6 | привод | передний | полный | 1 | A6L 3.0 |
| Mercedes-Benz Klasa S W223 | коробка | механика | автомат | 1 | Maybach S 680 4MATIC |
| Mercedes-Benz Klasa S W222 | привод | полный | задний | 1 | Mercedes-Maybach S 650 4MATIC |
| Ford EcoSport EcoSport II | коробка | механика | автомат | 1 | EcoSport SUV 1.0 EcoBoost |
| Ford Explorer Explorer V | привод | полный | передний | 1 | Explorer V R4 2.0 EcoBoost |
| Volvo S80 S80 II | коробка | механика | автомат | 1 | S80 Sedan 2.5 T |
| Volvo S90 S90 II | привод | передний | полный | 1 | S90 Sedan 2.0 B5 Benzynowy Mild Hybrid |
| Kia Optima Optima I | коробка | механика | автомат | 1 | Optima Sedan 2.0 DOHC |
| Hyundai Elantra Elantra VII | коробка | механика | автомат | 1 | Elantra Sedan 1.6 mpi |
| Hyundai Kona Kona II | коробка | механика | автомат | 1 | Kona Crossover 1.6 T-GDI |
| Mazda CX-7 CX-7 | коробка | механика | автомат | 1 | CX-7 SUV 2.3 |
| Honda CR-V CR-V III | коробка | механика | автомат | 1 | CR-V SUV 2.4 i-VTEC |
| Land Rover Range Rover Evoque Range Rover Evoque I | коробка | механика | автомат | 1 | Range Rover Evoque SUV Coupe 2.0 Si4 |
| Lexus LS LS IV | привод | задний | полный | 1 | LS Sedan 600h |
| Lexus IS IS II | коробка | механика | автомат | 1 | IS Sedan F |
| Porsche Panamera Panamera I | коробка | механика | автомат | 1 | Panamera Liftback 3.0 V6 |
| Mitsubishi Outlander Outlander II | коробка | механика | автомат | 1 | Outlander II 3.0 i V6 24V XL |
| Mitsubishi Galant Galant IX | коробка | механика | автомат | 1 | Galant IX 2.4 i 16V MIVEC |
| Dodge RAM RAM IV | привод | полный | задний | 1 | RAM IV 3.7 V6 |
| Chevrolet Malibu Malibu VI | коробка | механика | автомат | 1 | Malibu VI 2.4 H |
| Subaru Forester Forester III | коробка | механика | автомат | 1 | Forester III 2.0 |
| Subaru Solterra Solterra I | привод | передний | полный | 1 | Solterra I 71.4 kWh |
| Maserati Granturismo Granturismo I | коробка | механика | автомат | 1 | Granturismo I 4.7 i |
| VinFast VF7 VF 7 | привод | передний | полный | 1 | VF7 VF 7 VF 7 Eco FWD |
| Audi A6 C7 | привод | задний | полный | 1 | A6 S6 Limousine 4.0 tfsi |
| BMW X1 E84 | коробка | механика | автомат | 1 | X1 Crossover xDrive28i |
| BMW X3 F25 | коробка | механика | автомат | 1 | X3 SUV 2.0 28i |
| Ford Fiesta Mk7 | коробка | автомат | механика | 1 | Fiesta Hatchback 5d 1.0 EcoBoost |
| Mercedes-Benz Klasa C W204 | привод | полный | задний | 1 | Klasa C Coupe 250 BlueEFFICIENCY |
| Toyota Corolla E21 | коробка | автомат | механика | 1 | Corolla Sedan 1.6 Valvematic Dual VVT-i |
| Toyota RAV 4 XA30 | коробка | механика | автомат | 1 | RAV 4 MPV 2.4 i 16V VVT-i |
| Volvo XC60 XC60 I | коробка | механика | автомат | 1 | XC60 SUV 2.0 T5 DRIVE-E |

### Мягкий гибрид по реестру ЕС (проверить)

Реестр ЕС пишет гибриды отдельно (fuel mode H), мягкие тоже — чаще 48 В; 12-вольтовые страны часто пишут как обычный бензин / дизель. Сами не меняются: от этого зависит акциз.

Реестр — гибрид (в 3 странах и больше), у нас не мягкий гибрид: **0** версий; у нас мягкий гибрид, реестр — обычный: **0** версий.

| Что | Марка · модель · поколение | Версий | Например |
|---|---|---:|---|

### В реестре ЕС, а у нас такой модели нет

Названия наших марок, зарегистрированные новыми в 10 странах и больше, которые не легли ни на одну нашу модель: **104** (часть — версии под своим названием: GR Yaris, John Cooper Works, кемперы).

| Марка | Название в реестре | Стран | Годы |
|---|---|---:|---|
| Mercedes-Benz | EQC 400 4MATIC | 30 | 2019–2025 |
| Volkswagen | KOMBI | 29 | 2010–2025 |
| Audi | RS E-TRON GT | 28 | 2021–2025 |
| Toyota | 86 | 28 | 2012–2022 |
| Volvo | EC40 | 28 | 2024–2025 |
| Volvo | EX40 | 28 | 2024–2025 |
| Fiat | FIAT DOBLÃŠ | 26 | 2012–2013 |
| Porsche | 718 SPYDER RS | 26 | 2023–2025 |
| Fiat | TALENTO | 25 | 2016–2021 |
| Mercedes-Benz | MAYBACH GLS 600 | 25 | 2023–2025 |
| BMW | X REIHE | 24 | 2010–2021 |
| BYD | ATTO 3 | 24 | 2022–2025 |
| Maserati | GRECALE TROFEO | 24 | 2022–2025 |
| Renault | RENAULT 5 E-TECH ELECTRIC | 24 | 2024–2025 |
| Audi | SQ6 SUV E-TRON | 23 | 2024–2025 |
| Maserati | GRECALE GT | 23 | 2022–2025 |
| Mercedes-Benz | MARCO POLO | 23 | 2014–2025 |
| Subaru | WRX | 23 | 2014–2022 |
| Chevrolet | CORVETTE | 22 | 2010–2025 |
| Honda | FR-V | 22 | 2010–2017 |
| Maserati | GRECALE FOLGORE | 22 | 2023–2025 |
| Leapmotor | T03 | 21 | 2023–2025 |
| MG | MG S5 EV | 21 | 2025–2025 |
| Maserati | GRECALE MODENA | 21 | 2022–2025 |
| Maserati | MC20 | 21 | 2021–2025 |
| Mazda | MAZDA 6E | 21 | 2025–2025 |
| Mercedes-Benz | MERCEDES-AMG GT R | 21 | 2019–2024 |
| Renault | RENAULT 4 E-TECH ELECTRIC | 21 | 2025–2025 |
| Alfa Romeo | ALFA ROMEO SPORT WAGON | 20 | 2010–2013 |
| Leapmotor | B10 | 20 | 2025–2025 |
| MG | MG EHS PLUG-IN HYBRID | 20 | 2021–2025 |
| Mercedes-Benz | MERCEDES-AMG GT C | 20 | 2019–2024 |
| Audi | SQ6 SB E-TRON | 18 | 2025–2025 |
| Citroen | C2 | 18 | 2010–2018 |
| Ford | TOURNEO | 18 | 2010–2025 |
| MG | MG5 ELECTRIC | 18 | 2021–2025 |
| Maserati | MC20 CIELO | 18 | 2023–2025 |
| Mercedes-Benz | MAYBACH EQS 680 | 18 | 2023–2025 |
| Alfa Romeo | ALFA SPIDER | 17 | 2010–2015 |
| Alpine | A290 | 17 | 2024–2025 |
| Audi | S E-TRON GT | 17 | 2024–2025 |
| Hyundai | GETZ | 17 | 2010–2021 |
| Audi | RS E-TRON GT PERFORMANCE | 16 | 2024–2025 |
| BYD | HAN | 16 | 2022–2025 |
| Smart | #1 | 16 | 2022–2025 |
| Subaru | JUSTY | 16 | 2010–2023 |
| Audi | A8L | 15 | 2010–2020 |
| BMW | ACTIVEHYBRID 7 | 15 | 2010–2015 |
| BMW | Z REIHE | 15 | 2010–2016 |
| DFSK | DFSK E5 | 15 | 2024–2025 |
| JAECOO | JAECOO7 PHEV | 15 | 2025–2025 |
| Mercedes-Benz | EQT | 15 | 2023–2025 |
| Mercedes-Benz | MAYBACH SL 680 | 15 | 2024–2025 |
| OMODA | OMODA5 | 15 | 2023–2025 |
| Audi | AUDI A8L | 14 | 2010–2017 |
| BMW | ACTIVEHYBRID 5 | 14 | 2012–2017 |
| Chevrolet | LACETTI | 14 | 2010–2012 |
| DS | N 4 | 14 | 2025–2025 |
| Hyundai | TUCSONIX35 | 14 | 2013–2025 |
| JAECOO | JAECOO7 | 14 | 2024–2025 |
| Mercedes-Benz | MERCEDES-AMG GT | 14 | 2019–2023 |
| Nissan | NISSAN NV300 | 14 | 2016–2023 |
| OMODA | OMODA5 EV | 14 | 2024–2025 |
| Opel | TIGRA | 14 | 2010–2012 |
| Peugeot | 607 | 14 | 2010–2012 |
| Porsche | 991 CARRERA T | 14 | 2018–2024 |
| Seat | CORDOBA | 14 | 2010–2015 |
| Smart | #5 | 14 | 2024–2025 |
| Alpine | A110R | 13 | 2024–2025 |
| Cadillac | XT4 | 13 | 2019–2025 |
| MG | MG MARVEL R ELECTRIC | 13 | 2021–2025 |
| Mini | JOHNCOOPERWORKS ROADSTER | 13 | 2012–2016 |
| Opel | GT | 13 | 2010–2015 |
| Peugeot | 4008 | 13 | 2012–2025 |
| Porsche | 918 SPYDER | 13 | 2014–2021 |
| BMW | M COUPE | 12 | 2010–2014 |
| Cadillac | ATS | 12 | 2013–2022 |
| DFSK | 580 | 12 | 2018–2025 |
| Infiniti | INFINITI Q30S | 12 | 2016–2020 |
| Mercedes-Benz | ELECTRIC DRIVE | 12 | 2014–2018 |

## Рестайлинг: ручная проверка называет другой год (проверить)

Ручная проверка крупнейших поколений с одним источником (`data/model-facelifts-check.json`, 07.12: Википедия, пресс-релиз производителя или автомобильная пресса, с цитатой): год в пределах года от нашего — второй источник; иначе — здесь, значение не меняется.

| Марка · модель · поколение | У нас | Проверка (источник) |
|---|---|---|
| Alfa Romeo Giulia Giulia II | 2020 | 2022 (Википедия) |
| Alfa Romeo Stelvio Stelvio | 2020 | 2023 (Википедия) |
| Audi Q8 SQ8 | без рестайлинга | 2023 (Википедия) |
| Audi e-tron e-tron | 2024 | 2022 (Википедия) |
| BMW Seria 6 F06-F12-F13 | 2013 | 2015 (Википедия) |
| Citroen Grand C4 Picasso Grand C4 SpaceTourer | без рестайлинга | 2016 (Википедия) |
| Fiat Idea Idea I | 2005 | 2008 (пресса) |
| Fiat Talento Talento II | без рестайлинга | 2019 (Википедия) |
| Ford Econoline Econoline IV | 1996 | 2007 (пресса) |
| Ford Flex Flex | 2013 | 2011 (Википедия) |
| Honda Accord Accord VIII | 2015 | 2011 (Википедия) |
| Honda FR-V FR-V I | без рестайлинга | 2007 (Википедия) |
| Jaguar F-Type F-Type | 2016 | 2019 (Википедия) |
| KGM Musso Musso II | 2023 | 2021 (пресса) |
| Kia Magentis Magentis II | без рестайлинга | 2009 (Википедия) |
| Lexus NX NX II | 2023 | 2027 (пресса) |
| Mazda MX-5 MX-5 III | без рестайлинга | 2009 (Википедия) |
| Mitsubishi Pajero Pajero IV | 2012 | 2014 (пресса) |
| Mitsubishi Space Star Space Star | 2018 | 2016 (Википедия) |
| Nissan Leaf Leaf I | 2016 | 2013 (Википедия) |
| Nissan NV300 NV300 I | без рестайлинга | 2021 (Википедия) |
| Opel Corsa Corsa D | 2009 | 2011 (Википедия) |
| Peugeot Expert Expert III | 2026 | 2023 (Википедия) |
| Renault Alpine A110 Alpine A110 | 2023 | 2021 (Википедия) |
| Renault ZOE ZOE I | 2017 | 2019 (пресса) |
| Seat Alhambra Alhambra I | без рестайлинга | 2000 (Википедия) |
| Skoda Octavia Octavia I | 2004 | 2000 (Википедия) |
| Toyota Hiace Hiace V | 2007 | 2010 (производитель) |
| Toyota Land Cruiser Land Cruiser V | без рестайлинга | 2015 (Википедия) |
| Toyota Yaris Cross Yaris Cross IV | 2024 | 2026 (Википедия) |
| Volkswagen T6 (Multivan, Transporter) T5 Multivan | без рестайлинга | 2009 (Википедия) |
| Volkswagen T6 (Multivan, Transporter) T5 Transporter | без рестайлинга | 2009 (Википедия) |
| Volkswagen T6 (Multivan, Transporter) T6 | без рестайлинга | 2019 (Википедия) |
| Volvo C70 C70 II | 2011 | 2009 (Википедия) |
| Volvo EC40 EC40 I | без рестайлинга | 2026 (Википедия) |
| Volvo EX40 EX40 I | 2026 | 2022 (Википедия) |

## По источнику строки

| Источник строки | Версий | Мотор подтверждён | Годы подтверждены |
|---|---:|---:|---:|
| autocentrum | 14268 | 13087 (92 %) | 12996 (91 %) |
| ultimatespecs | 11141 | 10996 (99 %) | 10724 (96 %) |
| adac | 1140 | 781 (69 %) | 927 (81 %) |

## По маркам

Доля версий марки с подтверждённым значением (два источника).

| Марка | Моделей | Версий | Мотор | Годы | Фаза | Коробка | Привод |
|---|---:|---:|---:|---:|---:|---:|---:|
| Volkswagen | 30 | 2575 | 97 % | 91 % | 76 % | 85 % | 83 % |
| Mercedes-Benz | 40 | 2486 | 95 % | 89 % | 93 % | 93 % | 86 % |
| BMW | 26 | 2309 | 97 % | 99 % | 98 % | 92 % | 92 % |
| Audi | 19 | 2267 | 98 % | 100 % | 99 % | 95 % | 94 % |
| Ford | 33 | 1748 | 94 % | 91 % | 94 % | 90 % | 80 % |
| Renault | 29 | 1528 | 96 % | 97 % | 96 % | 92 % | 90 % |
| Volvo | 22 | 1303 | 98 % | 100 % | 93 % | 94 % | 82 % |
| Peugeot | 25 | 1302 | 97 % | 92 % | 96 % | 89 % | 91 % |
| Opel | 21 | 1208 | 91 % | 99 % | 89 % | 86 % | 85 % |
| Skoda | 16 | 1079 | 96 % | 98 % | 98 % | 92 % | 91 % |
| Toyota | 34 | 786 | 88 % | 86 % | 83 % | 83 % | 78 % |
| Fiat | 27 | 740 | 81 % | 89 % | 67 % | 85 % | 90 % |
| Citroen | 29 | 662 | 96 % | 85 % | 91 % | 91 % | 92 % |
| Kia | 26 | 570 | 95 % | 98 % | 88 % | 90 % | 81 % |
| Hyundai | 28 | 544 | 92 % | 95 % | 91 % | 86 % | 86 % |
| Seat | 10 | 535 | 97 % | 100 % | 77 % | 93 % | 87 % |
| Nissan | 29 | 398 | 80 % | 83 % | 84 % | 79 % | 77 % |
| Porsche | 7 | 396 | 95 % | 100 % | 89 % | 89 % | 73 % |
| Mazda | 19 | 372 | 90 % | 94 % | 95 % | 90 % | 90 % |
| Mini | 8 | 324 | 96 % | 97 % | 91 % | 95 % | 96 % |
| Land Rover | 8 | 311 | 90 % | 98 % | 84 % | 81 % | 72 % |
| Dacia | 8 | 268 | 95 % | 100 % | 94 % | 94 % | 92 % |
| Jaguar | 8 | 198 | 92 % | 100 % | 80 % | 97 % | 84 % |
| Alfa Romeo | 11 | 187 | 96 % | 98 % | 56 % | 87 % | 91 % |
| Chevrolet | 18 | 181 | 72 % | 62 % | 70 % | 73 % | 77 % |
| Honda | 18 | 181 | 83 % | 90 % | 68 % | 82 % | 79 % |
| Mitsubishi | 11 | 175 | 86 % | 84 % | 66 % | 71 % | 73 % |
| Jeep | 9 | 174 | 86 % | 91 % | 87 % | 77 % | 59 % |
| Suzuki | 14 | 172 | 86 % | 87 % | 83 % | 60 % | 66 % |
| Ssangyong | 9 | 135 | 54 % | 66 % | 60 % | 53 % | 45 % |
| Lexus | 14 | 133 | 78 % | 96 % | 91 % | 93 % | 75 % |
| Subaru | 13 | 122 | 82 % | 95 % | 71 % | 66 % | 80 % |
| KGM | 7 | 114 | 85 % | 53 % | 67 % | 39 % | 36 % |
| DS | 7 | 88 | 90 % | 100 % | 64 % | 86 % | 85 % |
| Cupra | 7 | 78 | 91 % | 96 % | 96 % | 88 % | 84 % |
| Smart | 5 | 77 | 98 % | 89 % | 75 % | 93 % | 42 % |
| Chrysler | 7 | 75 | 41 % | 21 % | 18 % | 44 % | 50 % |
| Genesis | 6 | 72 | 54 % | 26 % | 0 % | 93 % | 50 % |
| Infiniti | 12 | 70 | 80 % | 24 % | 21 % | 72 % | 45 % |
| Dodge | 10 | 62 | 61 % | 14 % | 37 % | 82 % | 61 % |
| Lancia | 6 | 55 | 89 % | 25 % | 14 % | 89 % | 81 % |
| Cadillac | 9 | 49 | 67 % | 67 % | 51 % | 67 % | 75 % |
| Maserati | 7 | 49 | 95 % | 73 % | 48 % | 83 % | 65 % |
| Tesla | 4 | 48 | 81 % | 100 % | 100 % | 100 % | 66 % |
| MG | 11 | 39 | 61 % | 53 % | 33 % | 58 % | 48 % |
| Isuzu | 1 | 34 | 55 % | 20 % | 0 % | 29 % | 26 % |
| Abarth | 2 | 30 | 100 % | 6 % | 6 % | 80 % | 93 % |
| BYD | 11 | 28 | 89 % | 96 % | 60 % | 85 % | 60 % |
| Leapmotor | 4 | 23 | 52 % | 86 % | 43 % | 39 % | 0 % |
| Polestar | 5 | 21 | 71 % | 76 % | 0 % | 90 % | 76 % |
| XPENG | 4 | 19 | 78 % | 52 % | 0 % | 78 % | 78 % |
| Maxus | 8 | 17 | 100 % | 52 % | 0 % | 100 % | 41 % |
| Alpine | 3 | 15 | 93 % | 100 % | 53 % | 93 % | 80 % |
| NIO | 5 | 13 | 100 % | 100 % | 0 % | 100 % | 100 % |
| DFSK | 8 | 12 | 75 % | 41 % | 0 % | 33 % | 33 % |
| GWM | 6 | 12 | 58 % | 66 % | 0 % | 58 % | 58 % |
| VinFast | 4 | 12 | 75 % | 33 % | 0 % | 100 % | 91 % |
| Lucid | 1 | 10 | 50 % | 100 % | 0 % | 100 % | 40 % |
| Zeekr | 3 | 10 | 50 % | 40 % | 0 % | 50 % | 50 % |
| BAIC | 6 | 8 | 75 % | 0 % | 0 % | 0 % | 0 % |
| Geely | 2 | 6 | 0 % | 0 % | 0 % | 0 % | 0 % |
| JAECOO | 2 | 6 | 83 % | 100 % | 100 % | 83 % | 66 % |
| Hongqi | 3 | 5 | 20 % | 0 % | 0 % | 0 % | 0 % |
| OMODA | 2 | 5 | 40 % | 40 % | 100 % | 20 % | 20 % |
| Seres | 2 | 5 | 80 % | 100 % | 0 % | 80 % | 80 % |
| INEOS | 1 | 4 | 100 % | 100 % | 0 % | 100 % | 100 % |
| Lynk&Co | 3 | 4 | 75 % | 25 % | 0 % | 50 % | 50 % |
| Aiways | 1 | 3 | 100 % | 0 % | 0 % | 100 % | 100 % |
| ORA | 1 | 2 | 100 % | 0 % | 0 % | 100 % | 100 % |
