# Plug-in, записанные полным гибридом: что исправлено (25.12.2026)

Правка в `main` платформы с 25.12.2026 (`86c538c0`, доска 3а.155) по «Да» владельца. **Выложена** 25.12 вместе с 3в.9 по «Да, выкладывай» владельца (сервер на `74cd571c`).

После независимой проверки денег у Volvo XC40 с 2022 года рядом с plug-in 262 л. с. добавлен мягкий гибрид B5 264 л. с. Поэтому у XC40 0 % ставится, только если в объявлении указан объём 1477 см³ или сказано plug-in.

Акциз считается так: база × ставка. База в примере 100 000 zł. Ставки из `platform/config/zrok.php` и `ag-knowledge/20-process/05-nalogi.md`: plug-in до 2000 см³ 0 % (до 31.12.2029, нужно zaświadczenie), гибрид до 2000 см³ 1,55 %, гибрид и plug-in 2001-3500 см³ 9,3 %, свыше 3500 см³ 18,6 %.

Разница касается объявлений, где написано только «гибрид». Если в названии есть P300e, T8, 4xe, Plug-in и подобное, программа и раньше ставила 0 %.

«ЕС», «реестр Великобритании», «реестр Франции»: официальные данные о зарегистрированных машинах (EEA, VCA, ADEME). ADAC: каталог немецкого автоклуба. Все они взяты из баз, уже собранных в проекте.

## Часть А. Модели из задачи

| Модель | Мощность, л. с. | Объём, см³ | Годы | Было в справочнике | Стало | Акциз на машине за 100 000 zł, было / стало | Источник |
|---|---|---|---|---|---|---|---|
| Alfa Romeo Tonale | 280 | 1332 | с 2022 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in, его годы с 2022 (было с 2023) | 1 550 zł / 0 zł | ADAC Tonale 1.3 T Plug-in 280, 2023-06; ЕС: plug-in с 2022 |
| Audi A8 | 462 | 2995 | с 2022 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC A8 60 TFSI e, PlugIn-Hybrid |
| Audi A8 | 449 | 2995 | 2020-2021 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC A8 60 TFSI e, PlugIn-Hybrid |
| BMW 2, полный привод | 224 | 1499 | 2018-2021 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC 225xe Active Tourer, PlugIn-Hybrid |
| BMW 2, полный привод | 224 | 1499 | 2015-2017 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC 225xe iPerformance, бензин и ток, 2016-03 |
| BMW 2, задний привод | 224 | 1499 | 2015-2017 | полный гибрид, механика | строка убрана: такой машины не было | не меняется | ADAC: 225xe только автомат и полный привод |
| BMW 7, задний привод | 394 | 2998 | 2019-2022 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC 745e, PlugIn-Hybrid |
| BMW 7, полный привод | 394 | 2998 | 2019-2022 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | ADAC 745e, PlugIn-Hybrid; autocentrum 745Le xDrive |
| BMW 7, задний привод | 326 | 1998 | 2015-2019 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in, его годы 2016-2019 (было 2018-2019) | 1 550 zł / 0 zł | ADAC 740e iPerformance, PlugIn-Hybrid, 2016-06 |
| BMW 7, полный привод | 326 | 1998 | 2015-2019 | только полный гибрид | plug-in, годы 2016-2019 | 1 550 zł / 0 zł | ADAC 740e iPerformance, PlugIn-Hybrid; autocentrum 740Le xDrive 2016-2019 |
| BMW i8 | 374 | 1499 | 2018 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC i8, PlugIn-Hybrid, 2018-05 |
| BMW i8 | 362 | 1499 | 2014-2018 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC i8 Coupe, бензин и ток, 2014-06; реестры ЕС и Великобритании: plug-in |
| BMW X2 | 220 | 1499 | 2020-2023 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC X2 xDrive25e, PlugIn-Hybrid |
| Citroen C5 Aircross | 225 | 1598 | 2020-2022 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC C5 Aircross Hybrid 225, PlugIn-Hybrid |
| DS DS4 | 225 | 1598 | с 2021 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in, его годы 2021-2025 (было 2021-2023) | 1 550 zł / 1 550 zł * | ADAC DS 4 E-Tense 225, PlugIn-Hybrid, до 2025-06 |
| DS DS7 | 300 | 1598 | 2017-2022 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in, его годы 2019-2022 (было 2020-2022) | 1 550 zł / 0 zł | ADAC DS 7 E-Tense 300, PlugIn-Hybrid |
| Ford Ranger | 279 | 2261 | с 2025 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC Ranger 2.3 EcoBoost PHEV, PlugIn-Hybrid |
| Hyundai Santa Fe | 288 | 1598 | с 2025 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Santa Fe Plug-in 288, PlugIn-Hybrid; полный гибрид 215/239 |
| Hyundai Santa Fe | 265 | 1598 | 2021-2024 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Santa Fe Plug-in 265, PlugIn-Hybrid; полный гибрид 230 |
| Hyundai Tucson, полный привод | 292 | 1598 | с 2026 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC Tucson PHEV 292; полный гибрид 245 |
| Hyundai Tucson, полный привод | 265 | 1598 | 2024-2026 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC Tucson Plug-in Allrad 265, PlugIn-Hybrid; полный гибрид 215/239 |
| Hyundai Tucson, полный привод | 265 | 1598 | 2021-2024 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Tucson Plug-in Allrad 265, PlugIn-Hybrid; полный гибрид 230 |
| Jaguar E-Pace | 309 | 1498 | 2020 | полный гибрид | строка убрана: plug-in появился позже, в рестайлинге, и там записан верно | 1 550 zł / 0 zł | ADAC E-Pace P300e, PlugIn-Hybrid, с 2021-03 (уже рестайлинг) |
| Jaguar F-Pace | 404 | 1997 | 2020 | полный гибрид | строка убрана: plug-in появился позже, в рестайлинге, и там записан верно | 1 550 zł / 0 zł | ADAC F-Pace P400e, PlugIn-Hybrid, с 2021-02 (уже рестайлинг) |
| Jeep Wrangler | 381 | 1995 | с 2021 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in, его годы с 2021 (было с 2023) | 1 550 zł / 0 zł | ADAC Wrangler 4xe, PlugIn-Hybrid; ЕС: plug-in с 2021 |
| Kia Optima | 205 | 1999 | 2019 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Optima Plugin-Hybrid, PlugIn-Hybrid |
| Kia Optima | 205 | 1999 | 2016-2018 | только полный гибрид | plug-in | 1 550 zł / 0 zł | реестр Великобритании: Optima plug-in 151 кВт 2017-2018; autocentrum PHEV с 2016 |
| Kia Sportage, передний привод | 288 | 1598 | с 2025 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in, его годы с 2025 (было с 2026) | 1 550 zł / 0 zł | ADAC Sportage Plug-In 288, PlugIn-Hybrid; полный гибрид 239 |
| Kia Sportage, полный привод | 288 | 1598 | с 2025 | только полный гибрид | plug-in | 1 550 zł / 0 zł | реестр Франции: Sportage plug-in 4x4 2026; ADAC Plug-In 288 |
| Land Rover Defender | 404 | 1997 | с 2021 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Defender P400e, PlugIn-Hybrid; P400 без «e», 400 л. с., 3,0 л |
| Land Rover Discovery Sport | 309 | 1497 | 2014-2019 | полный гибрид | строка убрана: plug-in появился позже, в рестайлинге, и там записан верно | 1 550 zł / 0 zł | ADAC Discovery Sport P300e, PlugIn-Hybrid, с 2020-04 (уже рестайлинг) |
| Land Rover Range Rover Evoque | 309 | 1497 | 2020-2024 | только полный гибрид | plug-in | 1 550 zł / 0 zł | реестр Великобритании: Evoque plug-in 2020-2023; ЕС: plug-in с 2020 |
| Land Rover Range Rover Sport | 404 | 1997 | 2017-2022 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Range Rover Sport P400e, PlugIn-Hybrid, с 2018-03 |
| Land Rover Range Rover Velar | 404 | 1997 | 2020-2024 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Velar P400e, PlugIn-Hybrid, с 2021-01 |
| Land Rover Range Rover Velar | 404 | 1997 | с 2024 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC Velar P400e (рестайлинг), бензин и ток, с 2023-02 |
| Mazda MX-30 | 170 | 830 | 2020-2023 | только полный гибрид | plug-in, годы с 2023 | 1 550 zł / 0 zł | ADAC MX-30 e-SKYACTIV R-EV, PlugIn-Hybrid, с 2023-02 по 2026-01 |
| Mercedes-Benz B | 218 | 1332 | 2020-2022 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC B 250 e, PlugIn-Hybrid |
| Mercedes-Benz B | 218 | 1332 | с 2023 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC B 250 e (рестайлинг), бензин и ток, с 2023-01 |
| Mercedes-Benz GLA | 218 | 1332 | 2020-2023 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC GLA 250 e, PlugIn-Hybrid |
| Mercedes-Benz GLA | 218 | 1332 | с 2023 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC GLA 250 e (рестайлинг), бензин и ток, с 2023-07; ЕС: plug-in |
| Mitsubishi Eclipse Cross | 188 | 2360 | с 2024 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC Eclipse Cross 2.4 Plug-In, PlugIn-Hybrid |
| Mitsubishi Eclipse Cross | 188 | 2360 | 2021-2024 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | ADAC Eclipse Cross 2.4 Plug-In, PlugIn-Hybrid, с 2021-03 |
| Mitsubishi Outlander | 306 | 2360 | с 2025 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC Outlander 2.4 Plug-In, PlugIn-Hybrid |
| Omoda 9 | 537 | 1499 | с 2025 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in, его годы с 2025 (было с 2026) | 1 550 zł / 0 zł | ADAC OMODA 9 1.5 TGDI PHEV, PlugIn-Hybrid |
| Opel Grandland | 224 | 1598 | 2020-2021 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC Grandland X Hybrid, бензин и ток, 2020-01 |
| Opel Grandland | 300 | 1598 | 2019-2021 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC Grandland X Hybrid4, бензин и ток, 2020-01 |
| Peugeot 3008 | 225 | 1598 | 2019-2020 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC 3008 HYBRID 225, бензин и ток, 2020-02 |
| Peugeot 308 | 180 | 1598 | с 2021 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC 308 Plug-In Hybrid 180, PlugIn-Hybrid |
| Porsche Cayenne | 470 | 2995 | с 2023 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in, его годы с 2023 (было с 2025) | 9 300 zł / 9 300 zł | ADAC Cayenne E-Hybrid, PlugIn-Hybrid, 2023-07 |
| Porsche Panamera | 470 | 2894 | с 2024 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC Panamera 4 E-Hybrid, PlugIn-Hybrid |
| Porsche Panamera | 544 | 2894 | с 2024 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC Panamera 4S E-Hybrid, PlugIn-Hybrid |
| Porsche Panamera | 782 | 3996 | с 2024 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 18 600 zł / 18 600 zł | справочник: Panamera Turbo S E-Hybrid plug-in; реестр Великобритании: plug-in 441 кВт |
| Porsche Panamera | 462 | 2894 | 2016-2020 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | ADAC Panamera 4 E-Hybrid, PlugIn-Hybrid; ЕС: plug-in 243 кВт |
| Renault Rafale | 300 | 1199 | с 2025 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Rafale Plug-in Hybrid 300, PlugIn-Hybrid; полный гибрид 200 |
| Seat Leon | 204 | 1395 | с 2020 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Leon e-HYBRID, PlugIn-Hybrid |
| Seat Tarraco | 245 | 1395 | 2021-2022 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC Tarraco 1.4 e-HYBRID, PlugIn-Hybrid |
| Seat Tarraco | 245 | 1395 | с 2022 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC Tarraco 1.4 e-HYBRID, бензин и ток, до 2024-08 |
| Toyota RAV 4, передний привод | 306 | 2487 | 2022-2025 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ultimatespecs RAV4 2.5 Plug-in Hybrid AWD-i; ЕС: plug-in |
| Toyota RAV 4, передний привод | 268 | 2487 | с 2026 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC RAV4 Plug-in 272 л. с. (200 кВт); полный гибрид 185/194 |
| Toyota RAV 4, полный привод | 304 | 2487 | с 2026 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 9 300 zł / 9 300 zł | ADAC RAV4 Plug-in AWD-i 309 л. с. (227 кВт); полный гибрид 185/194 |
| Volkswagen Touareg | 340 | 2995 | с 2023 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | ADAC Touareg eHybrid, PlugIn-Hybrid; autocentrum e-Hybrid и R |
| Volvo S90 | 391 | 1969 | 2019-2020 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC S90 T8 Twin Engine, PlugIn-Hybrid |
| Volvo V90 | 391 | 1969 | 2019-2020 | полный гибрид и plug-in | лишняя строка «гибрид» убрана, остался plug-in | 1 550 zł / 0 zł | ADAC S90/V90 T8 Twin Engine, PlugIn-Hybrid |
| Volvo XC40 | 262 | 1477 | с 2022 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC XC40 T5 Twin Engine, передний привод, бензин и ток; ЕС: plug-in до 2025 |

\* У DS 4 такую же мощность и объём имеет обычный бензиновый мотор, поэтому по одной мощности plug-in не узнать. 0 % будет, если в объявлении есть E-Tense или plug-in. BMW 225xe и 740e, Seat Tarraco и Seat Leon с 2023 года узнаются, только если в объявлении указан объём: у них есть другой мотор такой же мощности.

### Не тронуто: эти машины правда выпускались и полным гибридом, и plug-in

| Модель | Мощность, л. с. | Почему оставлено | Акциз «гибрида» без уточнения на 100 000 zł |
|---|---|---|---|
| Honda CR-V | 184 | ADAC: и Voll-Hybrid, и PlugIn-Hybrid | 1 550 zł |
| Hyundai IONIQ | 141 | ADAC: и Voll-Hybrid, и PlugIn-Hybrid | 1 550 zł |
| Kia Niro | 141 | ADAC: и Voll-Hybrid, и PlugIn-Hybrid | 1 550 zł |
| Toyota Prius | 122 | ADAC: и Voll-Hybrid, и PlugIn-Hybrid | 1 550 zł |

## Часть Б. Та же ошибка, найдена дополнительно (в задаче этих строк не было)

| Модель | Мощность, л. с. | Объём, см³ | Годы | Было в справочнике | Стало | Акциз на машине за 100 000 zł, было / стало | Источник |
|---|---|---|---|---|---|---|---|
| Kia Sorento | 265 | 1598 | с 2022 | только полный гибрид | plug-in, годы 2022-2024 | 1 550 zł / 0 zł | ADAC Sorento Plug-in-Hybrid 265, с 2021-01 по 2024-06; полный гибрид 215/230/239 |
| Kia Sorento | 265 | 1598 | 2021-2022 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC Sorento Plug-in-Hybrid 265, с 2021-01; полный гибрид 230 |
| Land Rover Range Rover | 404 | 1999 | 2017-2021 | только полный гибрид | plug-in | 1 550 zł / 0 zł | реестры ЕС и Великобритании: Range Rover plug-in 2,0 л 221 кВт (P400e) |
| Volvo S90 | 407 | 1969 | 2016-2020 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC S90 T8 Twin Engine 408 л. с., PlugIn-Hybrid |
| Volvo V90 | 407 | 1969 | 2017-2020 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC S90/V90 T8 Twin Engine 408 л. с., PlugIn-Hybrid |
| BMW i3 | 170 | 647 | 2017-2018 | только полный гибрид | plug-in | 1 550 zł / 0 zł | ADAC i3 с Range Extender: ток и бензин; реестры ЕС, Франции, Великобритании: plug-in |
| BMW i3 | 183 | 647 | 2017-2018 | только полный гибрид | plug-in | 1 550 zł / 0 zł | реестры ЕС и Великобритании: i3 647 см³, plug-in |
| Ford Explorer | 457 | 2956 | с 2020 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | реестр ЕС: Explorer 2956 см³ plug-in 2019-2025 |
| Mercedes-Benz AMG GT | 843 | 3982 | 2014-2017 | только полный гибрид | plug-in, годы 2021-2023 | 18 600 zł / 18 600 zł | реестр ЕС: AMG GT 63 S E, plug-in; autocentrum с 2021 |
| Mercedes-Benz S | 476 | 2996 | 2019-2020 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | ADAC S 560 e, PlugIn-Hybrid |
| Porsche Cayenne | 416 | 2995 | 2014-2017 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | реестр Франции: Cayenne plug-in 245 кВт 2015 (S E-Hybrid) |
| Porsche Panamera | 680 | 3996 | с 2024 | только полный гибрид | plug-in | 18 600 zł / 18 600 zł | реестр ЕС: Panamera 3996 см³ plug-in; Turbo E-Hybrid |
| Porsche Panamera | 680 | 3996 | 2017-2020 | только полный гибрид | plug-in | 18 600 zł / 18 600 zł | реестр ЕС: Panamera 3996 см³ plug-in 404 кВт; Turbo S E-Hybrid |
| Porsche Panamera | 416 | 2995 | 2013-2016 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | реестры Франции и Великобритании: Panamera plug-in 2014-2016 (S E-Hybrid) |
| Volkswagen Touareg | 462 | 2995 | 2020-2023 | только полный гибрид | plug-in | 9 300 zł / 9 300 zł | реестр Великобритании: Touareg plug-in 340 кВт (R eHybrid) |
| Chrysler Pacifica | 264 | 3605 | с 2017 | только полный гибрид | plug-in | 18 600 zł / 18 600 zł | реестр ЕС: Pacifica 3605 см³ plug-in |

## Исправлено следом 25.12.2026 по «Да, исправь» владельца (`2938e12d`)

| Модель | Мощность, л. с. | Объём, см³ | Годы | Было в справочнике | Стало | Акциз на машине за 100 000 zł, было / стало | Источник |
|---|---|---|---|---|---|---|---|
| Volvo S90 B5 | 264 | 1969 | с 2020 | plug-in | бензин, мягкий гибрид | 0 zł / 1 550 zł | autocentrum «B5 Benzynowy Mild Hybrid»; реестр ЕС: 184 кВт только гибрид без зарядки, 2020-2025 |
| Volvo S90 B6 | 314 | 1969 | 2020-2022 | plug-in | бензин, мягкий гибрид | 0 zł / 1 550 zł | autocentrum «B6 Benzynowy Mild Hybrid»; ADAC B6 220 кВт «Super»; реестр ЕС: 220 кВт только гибрид без зарядки |
| Volvo XC40 B5 | 264 | 1969 | 2020-2021 | не было | бензин, мягкий гибрид | без объёма в объявлении 0 zł / 1 550 zł | autocentrum «B5 Mild Hybrid» |
| BMW i3 с генератором | 170 | 647 | 2013-2017 | электро | plug-in | 1 550 zł / 0 zł | ADAC «Strom / Super Plus» с 2013-11; реестры ЕС, Великобритании и Франции |
| Mazda MX-30 R-EV | 170 | 830 | с 2023 | plug-in, но объём 1660 не узнавался | узнаётся и 830, и 1660 | с объёмом 1660: 1 550 zł / 0 zł | реестры ЕС и Великобритании: 1660 см³ |
