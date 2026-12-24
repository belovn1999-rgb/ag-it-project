#!/usr/bin/env python3
"""Page-1 data for the dependent filters (B61 stage 4, PROJECT-MOBILE.md 4.8).

Reads the tables of stages 3 and 5 and writes src/model-specs/<brand>.js (one file per
brand, loaded by src/mobile-model-specs.js when the brand is chosen) and
src/model-specs/index.js (brands, files, versions); per model:
window.AUTOGOOD_MODEL_SPECS_LOADED["<brand>"]["<brand>|<model>"] =
  gens:     [code, phase, from, to|null, mobileModel, liftYear|null] newest first
            phase: pre | fl | fl2 | upd | all
  versions: [gen index, fuel, cm3, hp, kW, gearbox, drive, mild, token, seats]
            fuel: petrol diesel hybrid_petrol hybrid_diesel plugin electric
                  (CNG/LPG/E85 count as petrol), gearbox a|m|"" (unknown),
            drive f|r|4|"" (unknown: stage-6 engine page without options), mild = year the mild hybrid starts (0 = none), token = BMW/Mercedes/Audi model
            number from the version name ("320", "m340", "220", "s3") for
            sub-models such as "320" or "C 220"; duplicates merged; seats = the counts
            its bodies can have, "5/7" (a third row at extra cost), "7", "" unknown
            (column "Места", tools/seats.py, 2026-11-02; last, so readers by index keep working);
            from, to|null = the years of the version itself ("Годы версии", tools/version_years.py, stage 28,
            2026-11-12): readers take them with a year's slack, a car is registered after it is built.
  trims:    [from, to|null, lines[], sport[], editions[]]
  bodies:   [gen index, types[], doors from, doors to, seats from, seats to, sliding 0|1]
            doors and seats from autocentrum.pl where data/model-engines.csv has them
            (with_autocentrum), otherwise from the ultimatespecs body names (body_of below, owner 2026-10-04):
            types = page-1 "Nadwozie" values (limousine estate suv hatchback
            coupe cabrio van_minibus); a 4-door coupe or liftback counts as
            both; doors and seats are ranges, wide where a name does not say.

Run after tools/build-model-engine-table.py and tools/build-model-trims.py:

    python3 tools/build-model-specs.py
"""
import csv
import datetime
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PHASES = {"дорестайлинг": "pre", "рестайлинг": "fl", "рестайлинг 2": "fl2", "обновление": "upd", "весь выпуск": "all"}
FUELS = {
    "бензин": "petrol", "газ (CNG)": "petrol", "газ (LPG)": "petrol", "бензин/E85 (Flexible Fuel)": "petrol",
    "дизель": "diesel", "гибрид": "hybrid_petrol", "гибрид (дизель)": "hybrid_diesel",
    "плагин-гибрид": "plugin", "электро": "electric",
}
GEARBOX = {"автомат": "a", "автомат (робот)": "a", "механика": "m"}
DRIVE = {"передний": "f", "задний": "r", "полный": "4"}
# Base trims are no words a listing carries: they would only narrow the search to nothing.
BASE_TRIMS = {"basis", "base", "standard", "podstawowa"}


def years(text):
    match = re.match(r"(\d{4})\s*–\s*(\d{4}|н\. в\.)", text)
    if not match:
        return None, None
    return int(match.group(1)), (None if match.group(2) == "н. в." else int(match.group(2)))


def token(brand, name):
    lower = name.lower()
    if brand == "BMW":
        match = re.search(r"\b(m?\d{3})[a-z]*\b", lower) or re.search(r"\b(m\d)\b", lower)
        return match.group(1) if match else ""
    if brand == "Mercedes-Benz":
        cleaned = re.sub(r"\(?\b[wcxvs]\d{3}\b\)?", " ", lower)
        match = re.search(r"(?<![\d.])(\d{2,3})(?![\d.]|\s?hp|\s?ps|\s?kw)", cleaned)
        return match.group(1) if match else ""
    if brand == "Audi":
        match = re.search(r"\b(rs ?q?\d|s ?q?\d)\b", lower)
        return match.group(1).replace(" ", "") if match else ""
    return ""


# Page-1 body types of a version from its ultimatespecs body name ("Golf 7
# Variant", "A3 Sportback (8V 2016)", "F36 4 Series Gran Coupe"); a name with
# no body word takes the model's own default.
VAN_MODELS = {("Ford", "C-Max"), ("Ford", "S-Max"), ("Renault", "Trafic"), ("Volkswagen", "T6"), ("Volkswagen", "Touran"), ("Renault", "Scenic")}
SUV_MODELS = {
    ("Audi", "Q3"), ("Audi", "Q5"), ("Audi", "Q7"), ("BMW", "X1"), ("BMW", "X3"), ("BMW", "X5"), ("Ford", "Kuga"),
    ("Mercedes-Benz", "GLC"), ("Mercedes-Benz", "GLE"), ("Peugeot", "2008"), ("Peugeot", "3008"), ("Peugeot", "5008"),
    ("Renault", "Captur"), ("Renault", "Kadjar"), ("Skoda", "Kamiq"), ("Skoda", "Karoq"), ("Skoda", "Kodiaq"),
    ("Toyota", "C-HR"), ("Toyota", "RAV 4"), ("Volvo", "XC40"), ("Volvo", "XC60"), ("Volvo", "XC90"),
    ("Volkswagen", "T-Roc"), ("Volkswagen", "Tiguan"),
}
DEFAULT_TYPE = {
    ("Audi", "A3"): "hatchback", ("Audi", "A4"): "limousine", ("Audi", "A5"): "coupe", ("Audi", "A6"): "limousine",
    ("BMW", "1"): "hatchback", ("BMW", "3"): "limousine", ("BMW", "4"): "coupe", ("BMW", "5"): "limousine",
    ("Ford", "Fiesta"): "hatchback", ("Ford", "Focus"): "hatchback", ("Ford", "Mondeo"): "limousine",
    ("Mercedes-Benz", "A"): "hatchback", ("Mercedes-Benz", "C"): "limousine", ("Mercedes-Benz", "E"): "limousine",
    ("Mercedes-Benz", "S"): "limousine", ("Mercedes-Benz", "CLA"): "coupe+limousine",
    ("Peugeot", "208"): "hatchback", ("Peugeot", "308"): "hatchback", ("Peugeot", "508"): "limousine",
    ("Renault", "Clio"): "hatchback", ("Renault", "Megane"): "hatchback", ("Skoda", "Fabia"): "hatchback",
    ("Skoda", "Octavia"): "limousine", ("Skoda", "Superb"): "limousine", ("Toyota", "Auris"): "hatchback",
    ("Toyota", "Avensis"): "limousine+estate", ("Toyota", "Camry"): "limousine", ("Toyota", "Corolla"): "limousine",
    ("Toyota", "Yaris"): "hatchback", ("Volvo", "S60"): "limousine", ("Volvo", "V40"): "hatchback",
    ("Volvo", "V60"): "estate", ("Volkswagen", "Golf"): "hatchback", ("Volkswagen", "Passat"): "limousine",
    ("Volkswagen", "Polo"): "hatchback",
}
# B61 stage 6: the other models of the 10 brands (autocentrum.pl body names are Polish:
# "SUV", "Crossover", "Furgon", "Kombi", "Liftback"...); keys are the page-1 model values.
VAN_MODELS |= {
    ("Ford", "B-Max"), ("Ford", "Galaxy"), ("Ford", "Tourneo Connect"), ("Ford", "Tourneo Courier"), ("Ford", "Tourneo Custom"),
    ("Ford", "Transit"), ("Ford", "Transit Connect"), ("Ford", "Transit Courier"), ("Ford", "Transit Custom"), ("Ford", "Econoline"),
    ("Mercedes-Benz", "B"), ("Mercedes-Benz", "V"), ("Mercedes-Benz", "Vito"), ("Mercedes-Benz", "Viano"), ("Mercedes-Benz", "Citan"),
    ("Mercedes-Benz", "Sprinter"), ("Mercedes-Benz", "EQV"), ("Mercedes-Benz", "R"), ("Mercedes-Benz", "T-Class"),
    ("Peugeot", "807"), ("Peugeot", "Bipper"), ("Peugeot", "Boxer"), ("Peugeot", "Expert"), ("Peugeot", "Partner"), ("Peugeot", "Rifter"),
    ("Peugeot", "Traveller"), ("Renault", "Espace"), ("Renault", "Kangoo"), ("Renault", "Master"), ("Renault", "Modus"), ("Renault", "Express"),
    ("Skoda", "Roomster"), ("Skoda", "Praktik"), ("Toyota", "Proace (Verso)"), ("Toyota", "Proace City"), ("Toyota", "Verso"),
    ("Toyota", "Verso-S"), ("Toyota", "Previa"), ("Toyota", "Sienna"), ("Toyota", "Hiace"), ("Volkswagen", "Caddy"),
    ("Volkswagen", "Crafter"), ("Volkswagen", "Sharan"), ("Volkswagen", "ID. Buzz"),
}
SUV_MODELS |= {
    ("Audi", "Q2"), ("Audi", "Q4"), ("Audi", "Q6 e-tron"), ("Audi", "Q8"), ("Audi", "e-tron"), ("BMW", "X2"), ("BMW", "X4"), ("BMW", "X6"),
    ("BMW", "X7"), ("BMW", "XM"), ("BMW", "iX"), ("BMW", "iX1"), ("BMW", "iX2"), ("BMW", "iX3"), ("Ford", "EcoSport"), ("Ford", "Edge"),
    ("Ford", "Escape"), ("Ford", "Explorer"), ("Ford", "Puma"), ("Ford", "Mustang Mach-E"), ("Ford", "Flex"), ("Mercedes-Benz", "GLA"),
    ("Mercedes-Benz", "GLB"), ("Mercedes-Benz", "GLK"), ("Mercedes-Benz", "GLS"), ("Mercedes-Benz", "GL"), ("Mercedes-Benz", "ML"),
    ("Mercedes-Benz", "G"), ("Mercedes-Benz", "EQA"), ("Mercedes-Benz", "EQB"), ("Peugeot", "4007"), ("Renault", "Arkana"),
    ("Renault", "Austral"), ("Renault", "Koleos"), ("Renault", "Rafale"), ("Renault", "Symbioz"), ("Renault", "Megane E-TECH"),
    ("Skoda", "Enyaq"), ("Skoda", "Elroq"), ("Skoda", "Epiq"), ("Skoda", "Yeti"), ("Toyota", "Land Cruiser"), ("Toyota", "Highlander"),
    ("Toyota", "Corolla Cross"), ("Toyota", "bZ4X"), ("Toyota", "Urban Cruiser"), ("Toyota", "Sequoia"), ("Toyota", "FJ"),
    ("Volvo", "C40"), ("Volvo", "EX30"), ("Volvo", "EX60"), ("Volvo", "EX90"), ("Volkswagen", "T-Cross"), ("Volkswagen", "Taigo"),
    ("Volkswagen", "Tayron"), ("Volkswagen", "Touareg"), ("Volkswagen", "ID.4"), ("Volkswagen", "ID.5"),
}
PICKUP_MODELS = {("Ford", "Ranger"), ("Mercedes-Benz", "X"), ("Toyota", "Hilux"), ("Toyota", "Tacoma"), ("Volkswagen", "Amarok")}
DEFAULT_TYPE.update({
    ("Audi", "A1"): "hatchback", ("Audi", "A7"): "limousine", ("Audi", "A8"): "limousine", ("Audi", "R8"): "coupe", ("Audi", "TT"): "coupe",
    ("BMW", "2"): "coupe", ("BMW", "6"): "coupe", ("BMW", "7"): "limousine", ("BMW", "8"): "coupe", ("BMW", "Z4"): "cabrio",
    ("BMW", "i3"): "hatchback", ("BMW", "i4"): "limousine", ("BMW", "i5"): "limousine", ("BMW", "i7"): "limousine", ("BMW", "i8"): "coupe",
    ("Ford", "Capri"): "suv", ("Ford", "Crown"): "limousine", ("Ford", "Fusion"): "hatchback", ("Ford", "Ka/Ka+"): "hatchback",
    ("Ford", "Mustang"): "coupe", ("Ford", "Taurus"): "limousine", ("Mercedes-Benz", "AMG GT"): "coupe", ("Mercedes-Benz", "CL"): "coupe",
    ("Mercedes-Benz", "CLC"): "coupe", ("Mercedes-Benz", "CLE"): "coupe", ("Mercedes-Benz", "CLK"): "coupe", ("Mercedes-Benz", "CLS"): "limousine",
    ("Mercedes-Benz", "EQE"): "limousine", ("Mercedes-Benz", "EQS"): "limousine", ("Mercedes-Benz", "SL"): "cabrio",
    ("Mercedes-Benz", "SLC"): "cabrio", ("Mercedes-Benz", "SLK"): "cabrio", ("Mercedes-Benz", "SLS AMG"): "coupe",
    ("Peugeot", "107"): "hatchback", ("Peugeot", "108"): "hatchback", ("Peugeot", "206"): "hatchback", ("Peugeot", "207"): "hatchback",
    ("Peugeot", "301"): "limousine", ("Peugeot", "307"): "hatchback", ("Peugeot", "407"): "limousine", ("Peugeot", "408"): "limousine",
    ("Peugeot", "RCZ"): "coupe", ("Renault", "Fluence"): "limousine", ("Renault", "Laguna"): "hatchback", ("Renault", "Latitude"): "limousine",
    ("Renault", "Talisman"): "limousine", ("Renault", "Twingo"): "hatchback", ("Renault", "Wind"): "cabrio", ("Renault", "ZOE"): "hatchback",
    ("Skoda", "Citigo"): "hatchback", ("Skoda", "Rapid"): "limousine", ("Skoda", "Scala"): "hatchback", ("Toyota", "Aygo (X)"): "hatchback",
    ("Toyota", "GT86"): "coupe", ("Toyota", "IQ"): "hatchback", ("Toyota", "Matrix"): "hatchback", ("Toyota", "Prius"): "hatchback",
    ("Toyota", "Supra"): "coupe", ("Toyota", "Dyna"): "other", ("Volvo", "C30"): "hatchback", ("Volvo", "C70"): "cabrio",
    ("Volvo", "ES90"): "limousine", ("Volvo", "S40"): "limousine", ("Volvo", "S80"): "limousine", ("Volvo", "S90"): "limousine",
    ("Volvo", "V50"): "estate", ("Volvo", "V70"): "estate", ("Volvo", "V90"): "estate", ("Volvo", "XC70"): "estate",
    ("Volkswagen", "Arteon"): "limousine", ("Volkswagen", "Beetle"): "hatchback", ("Volkswagen", "CC"): "limousine",
    ("Volkswagen", "Eos"): "cabrio", ("Volkswagen", "Fox"): "hatchback", ("Volkswagen", "ID.3"): "hatchback", ("Volkswagen", "ID.7"): "limousine",
    ("Volkswagen", "Jetta"): "limousine", ("Volkswagen", "Phaeton"): "limousine", ("Volkswagen", "Scirocco"): "coupe",
    ("Volkswagen", "up!"): "hatchback",
})
# B61 stage 6, variant B (owner 2026-10-10): Kia, Hyundai, Opel, Seat, Cupra, Mazda, Nissan, Citroen.
VAN_MODELS |= {
    ("Kia", "Carens"), ("Kia", "Carnival"), ("Kia", "Venga"), ("Kia", "PV5"), ("Hyundai", "H-1"), ("Hyundai", "ix20"),
    ("Hyundai", "Matrix"), ("Opel", "Combo"), ("Opel", "Meriva"), ("Opel", "Movano"), ("Opel", "Vivaro"), ("Opel", "Zafira"),
    ("Seat", "Alhambra"), ("Seat", "Altea"), ("Mazda", "5"), ("Mazda", "MPV"), ("Mazda", "Premacy"), ("Nissan", "Evalia"),
    ("Nissan", "Interstar"), ("Nissan", "NV200"), ("Nissan", "Primastar"), ("Nissan", "Quest"), ("Nissan", "Townstar"),
    ("Citroen", "Berlingo"), ("Citroen", "C3 Picasso"), ("Citroen", "C4 Picasso"), ("Citroen", "C4 SpaceTourer"),
    ("Citroen", "Grand C4 Picasso / SpaceTourer"), ("Citroen", "C8"), ("Citroen", "Jumper"), ("Citroen", "Jumpy"),
    ("Citroen", "Nemo"), ("Citroen", "SpaceTourer"), ("Citroen", "Xsara Picasso"),
}
SUV_MODELS |= {
    ("Kia", "EV2"), ("Kia", "EV3"), ("Kia", "EV5"), ("Kia", "EV9"), ("Kia", "Niro"), ("Kia", "Sorento"), ("Kia", "Sportage"),
    ("Kia", "Stonic"), ("Kia", "XCeed"), ("Hyundai", "BAYON"), ("Hyundai", "Grand Santa Fe"), ("Hyundai", "ix35"), ("Hyundai", "KONA"),
    ("Hyundai", "SANTA FE"), ("Hyundai", "TUCSON"), ("Hyundai", "IONIQ 5"), ("Hyundai", "IONIQ 9"), ("Hyundai", "INSTER"),
    ("Opel", "Antara"), ("Opel", "Crossland (X)"), ("Opel", "Frontera"), ("Opel", "Grandland (X)"), ("Opel", "Mokka"),
    ("Seat", "Arona"), ("Seat", "Ateca"), ("Seat", "Tarraco"), ("Cupra", "Ateca"), ("Cupra", "Formentor"), ("Cupra", "Terramar"),
    ("Cupra", "Tavascan"), ("Mazda", "CX-3"), ("Mazda", "CX-30"), ("Mazda", "CX-5"), ("Mazda", "CX-60"), ("Mazda", "CX-7"),
    ("Mazda", "CX-80"), ("Mazda", "CX-9"), ("Mazda", "MX-30"), ("Mazda", "Tribute"), ("Nissan", "Ariya"), ("Nissan", "Juke"),
    ("Nissan", "Murano"), ("Nissan", "Pathfinder"), ("Nissan", "Qashqai"), ("Nissan", "X-Trail"), ("Citroen", "C-Crosser"),
    ("Citroen", "C3 Aircross"), ("Citroen", "C4 Aircross"), ("Citroen", "C5 Aircross"),
}
PICKUP_MODELS |= {("Nissan", "Navara"), ("Nissan", "NP 300"), ("Nissan", "Titan")}
DEFAULT_TYPE.update({
    ("Kia", "cee'd / Ceed"): "hatchback", ("Kia", "pro cee'd / ProCeed"): "estate", ("Kia", "EV4"): "hatchback",
    ("Kia", "EV6"): "suv", ("Kia", "K4"): "hatchback", ("Kia", "Magentis"): "limousine", ("Kia", "Opirus"): "limousine",
    ("Kia", "Optima"): "limousine", ("Kia", "Picanto"): "hatchback", ("Kia", "Rio"): "hatchback", ("Kia", "Soul"): "hatchback",
    ("Kia", "Stinger"): "limousine", ("Hyundai", "Accent"): "limousine", ("Hyundai", "Elantra"): "limousine",
    ("Hyundai", "Genesis"): "limousine", ("Hyundai", "Grandeur"): "limousine", ("Hyundai", "i10"): "hatchback",
    ("Hyundai", "i20"): "hatchback", ("Hyundai", "i30"): "hatchback", ("Hyundai", "i40"): "limousine",
    ("Hyundai", "IONIQ"): "hatchback", ("Hyundai", "IONIQ 3"): "hatchback", ("Hyundai", "IONIQ 6"): "limousine",
    ("Hyundai", "SONATA"): "limousine", ("Hyundai", "Veloster"): "hatchback", ("Opel", "Adam"): "hatchback",
    ("Opel", "Agila"): "hatchback", ("Opel", "Astra"): "hatchback", ("Opel", "Cascada"): "cabrio", ("Opel", "Corsa"): "hatchback",
    ("Opel", "Insignia"): "limousine", ("Seat", "Exeo"): "limousine", ("Seat", "Ibiza"): "hatchback", ("Seat", "Leon"): "hatchback",
    ("Seat", "Mii"): "hatchback", ("Seat", "Toledo"): "limousine", ("Cupra", "Born"): "hatchback", ("Cupra", "Leon"): "hatchback",
    ("Cupra", "Raval"): "hatchback", ("Mazda", "2"): "hatchback", ("Mazda", "3"): "hatchback", ("Mazda", "6"): "limousine",
    ("Mazda", "MX-5"): "cabrio", ("Mazda", "RX-8"): "coupe", ("Nissan", "370Z"): "coupe", ("Nissan", "GT-R"): "coupe",
    ("Nissan", "Altima"): "limousine", ("Nissan", "Leaf"): "hatchback", ("Nissan", "Micra"): "hatchback", ("Nissan", "Note"): "hatchback",
    ("Nissan", "Pulsar"): "hatchback", ("Nissan", "Sentra"): "limousine", ("Nissan", "Skyline"): "limousine", ("Nissan", "Tiida"): "hatchback",
    ("Citroen", "C-Elysée"): "limousine", ("Citroen", "C1"): "hatchback", ("Citroen", "C3"): "hatchback", ("Citroen", "C4"): "hatchback",
    ("Citroen", "C4 Cactus"): "hatchback", ("Citroen", "C4 X"): "limousine", ("Citroen", "C5"): "limousine",
    ("Citroen", "C5 X"): "limousine", ("Citroen", "C6"): "limousine",
})
# B61 item 4 (2026-10-20): models added later; single-engine pages name no body.
VAN_MODELS |= {("Hyundai", "STARIA")}
SUV_MODELS |= {("Toyota", "Yaris Cross"), ("Kia", "Seltos"), ("Mazda", "CX-6e"), ("Ford", "Bronco")}
PICKUP_MODELS |= {("Ford", "F 150")}
DEFAULT_TYPE.update({
    ("Opel", "Karl"): "hatchback", ("Opel", "Ampera"): "hatchback", ("Nissan", "Pixo"): "hatchback",
    ("Nissan", "Cube"): "van_minibus+hatchback", ("Peugeot", "iOn"): "hatchback", ("Citroen", "C-Zero"): "hatchback",
    ("Citroen", "DS3"): "hatchback", ("Citroen", "DS4"): "hatchback", ("Citroen", "DS5"): "hatchback",
    ("Renault", "Twizy"): "hatchback", ("Renault", "Alpine A110"): "coupe", ("Toyota", "GR86"): "coupe",
    ("Volkswagen", "ID. Polo"): "hatchback", ("Audi", "e-tron GT"): "limousine",
})
# B61 new brands, wave 1 (owner 2026-10-21): Fiat, Jeep, Honda, Suzuki, Land Rover, Dacia, Lexus, Porsche, Mitsubishi, Mini.
SUV_MODELS |= {
    ("Fiat", "500X"), ("Fiat", "600"), ("Fiat", "Freemont"), ("Fiat", "Sedici"), ("Jeep", "Avenger"), ("Jeep", "Compass"),
    ("Jeep", "Grand Cherokee"), ("Jeep", "Renegade"), ("Jeep", "Wrangler"), ("Jeep", "Cherokee"), ("Jeep", "Commander"),
    ("Jeep", "Patriot"), ("Honda", "CR-V"), ("Honda", "HR-V"), ("Honda", "ZR-V"), ("Honda", "e:Ny1"), ("Honda", "Pilot"),
    ("Honda", "Element"), ("Suzuki", "Vitara"), ("Suzuki", "Grand Vitara"), ("Suzuki", "(SX4) S-Cross"), ("Suzuki", "Jimny"),
    ("Suzuki", "Across"), ("Land Rover", "Defender"), ("Land Rover", "Discovery"), ("Land Rover", "Discovery Sport"),
    ("Land Rover", "Range Rover"), ("Land Rover", "Range Rover Evoque"), ("Land Rover", "Range Rover Sport"),
    ("Land Rover", "Range Rover Velar"), ("Land Rover", "Freelander"), ("Dacia", "Duster"), ("Dacia", "Bigster"),
    ("Lexus", "NX"), ("Lexus", "RX"), ("Lexus", "UX"), ("Lexus", "LX"), ("Lexus", "LBX"), ("Lexus", "RZ"),
    ("Porsche", "Cayenne"), ("Porsche", "Macan"), ("Mitsubishi", "ASX"), ("Mitsubishi", "Eclipse Cross"),
    ("Mitsubishi", "Outlander"), ("Mitsubishi", "Pajero"), ("Mini", "Countryman"), ("Mini", "Paceman"), ("Mini", "Aceman"),
}
VAN_MODELS |= {
    ("Fiat", "Doblo"), ("Fiat", "Ducato"), ("Fiat", "Fiorino"), ("Fiat", "Qubo"), ("Fiat", "Scudo"), ("Fiat", "Ulysse"),
    ("Fiat", "Multipla"), ("Fiat", "Idea"), ("Fiat", "500L"), ("Dacia", "Lodgy"), ("Dacia", "Jogger"), ("Dacia", "Dokker"),
    ("Honda", "Odyssey"), ("Mitsubishi", "Grandis"), ("Lexus", "LM"),
}
PICKUP_MODELS |= {("Fiat", "Fullback"), ("Mitsubishi", "L200"), ("Jeep", "Gladiator")}
DEFAULT_TYPE.update({
    ("Fiat", "500"): "hatchback", ("Fiat", "Panda"): "hatchback", ("Fiat", "Grande Panda"): "hatchback", ("Fiat", "Tipo"): "limousine",
    ("Fiat", "Punto"): "hatchback", ("Fiat", "Bravo"): "hatchback", ("Fiat", "Linea"): "limousine", ("Fiat", "Albea"): "limousine",
    ("Fiat", "Croma"): "estate", ("Fiat", "Seicento"): "hatchback", ("Fiat", "124 Spider"): "cabrio",
    ("Honda", "Civic"): "hatchback", ("Honda", "Jazz"): "hatchback", ("Honda", "CR-Z"): "coupe", ("Honda", "Insight"): "hatchback",
    ("Honda", "e"): "hatchback", ("Honda", "Accord"): "limousine", ("Honda", "City"): "limousine", ("Honda", "Legend"): "limousine",
    ("Honda", "NSX"): "coupe", ("Honda", "Prelude"): "coupe", ("Suzuki", "Swift"): "hatchback", ("Suzuki", "Alto"): "hatchback",
    ("Suzuki", "Baleno"): "hatchback", ("Suzuki", "Splash"): "hatchback", ("Suzuki", "Celerio"): "hatchback",
    ("Suzuki", "Ignis"): "hatchback", ("Suzuki", "SX4"): "hatchback", ("Suzuki", "Kizashi"): "limousine", ("Suzuki", "Swace"): "estate",
    ("Dacia", "Logan"): "limousine", ("Dacia", "Sandero"): "hatchback", ("Dacia", "Spring"): "hatchback",
    ("Lexus", "ES"): "limousine", ("Lexus", "LS"): "limousine", ("Lexus", "GS"): "limousine", ("Lexus", "IS"): "limousine",
    ("Lexus", "CT"): "hatchback", ("Lexus", "RC"): "coupe", ("Lexus", "LC"): "coupe", ("Porsche", "911"): "coupe",
    ("Porsche", "Boxster"): "cabrio", ("Porsche", "Cayman"): "coupe", ("Porsche", "Panamera"): "limousine",
    ("Porsche", "Taycan"): "limousine", ("Mitsubishi", "Colt"): "hatchback", ("Mitsubishi", "Space Star"): "hatchback",
    ("Mitsubishi", "Lancer"): "limousine", ("Mitsubishi", "Galant"): "limousine", ("Mitsubishi", "i-MiEV"): "hatchback",
    ("Mini", "Cooper"): "hatchback", ("Mini", "Clubman"): "estate", ("Mini", "Coupe"): "coupe", ("Mini", "Roadster"): "cabrio",
    ("Mini", "Cabrio"): "cabrio",
})
# Facelift years of long generations from Wikipedia (tools/collect-facelifts-wiki.py).
FACELIFTS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "model-facelifts-wiki.json")
FACELIFTS = json.load(open(FACELIFTS_PATH, encoding="utf8")) if os.path.exists(FACELIFTS_PATH) else {}
FACELIFTS_MANUAL_PATH = FACELIFTS_PATH.replace("model-facelifts-wiki.json", "model-facelifts-manual.json")
FACELIFTS_MANUAL = json.load(open(FACELIFTS_MANUAL_PATH, encoding="utf8")) if os.path.exists(FACELIFTS_MANUAL_PATH) else {}
# B61 new brands, wave 2 (owner 2026-10-22): Alfa Romeo, Dodge, Chevrolet, MG, Subaru, Jaguar, Chrysler, BYD, DS, Jaecoo, Omoda.
SUV_MODELS |= {
    ("Alfa Romeo", "Stelvio"), ("Alfa Romeo", "Tonale"), ("Alfa Romeo", "Junior"), ("Dodge", "Durango"), ("Dodge", "Journey"),
    ("Dodge", "Nitro"), ("Chevrolet", "Captiva"), ("Chevrolet", "Trailblazer"), ("Chevrolet", "Tahoe"), ("Chevrolet", "Suburban"),
    ("Chevrolet", "Trax"), ("MG", "HS"), ("MG", "ZS"), ("Subaru", "Forester"), ("Subaru", "Outback"), ("Subaru", "Solterra"),
    ("Subaru", "Tribeca"), ("Subaru", "XV"), ("Subaru", "Crosstrek"), ("Jaguar", "E-Pace"), ("Jaguar", "F-Pace"), ("Jaguar", "I-Pace"),
    ("Chrysler", "Aspen"), ("BYD", "SEAL U"), ("BYD", "SEALION 7"), ("BYD", "ATTO 2"), ("BYD", "TANG"), ("DS", "DS3 Crossback"),
    ("DS", "DS7 (Crossback)"), ("JAECOO", "7"), ("JAECOO", "5"), ("OMODA", "5"), ("OMODA", "9"),
}
VAN_MODELS |= {("Dodge", "Grand Caravan"), ("Chrysler", "Pacifica"), ("Chrysler", "Grand Voyager"), ("Chrysler", "Voyager"),
               ("Chevrolet", "Orlando"), ("Subaru", "Trezia")}
PICKUP_MODELS |= {("Dodge", "RAM"), ("Chevrolet", "Avalanche"), ("Chevrolet", "Silverado")}
DEFAULT_TYPE.update({
    ("Alfa Romeo", "Giulia"): "limousine", ("Alfa Romeo", "147"): "hatchback", ("Alfa Romeo", "159"): "limousine",
    ("Alfa Romeo", "4C"): "coupe", ("Alfa Romeo", "Brera"): "coupe", ("Alfa Romeo", "Giulietta"): "hatchback",
    ("Alfa Romeo", "GT"): "coupe", ("Alfa Romeo", "MiTo"): "hatchback", ("Dodge", "Avenger"): "limousine",
    ("Dodge", "Challenger"): "coupe", ("Dodge", "Charger"): "limousine", ("Dodge", "Caliber"): "hatchback", ("Dodge", "Viper"): "coupe",
    ("Chevrolet", "Aveo"): "hatchback", ("Chevrolet", "Camaro"): "coupe", ("Chevrolet", "Spark"): "hatchback",
    ("Chevrolet", "Cruze"): "limousine", ("Chevrolet", "Epica"): "limousine", ("Chevrolet", "HHR"): "estate",
    ("Chevrolet", "Impala"): "limousine", ("Chevrolet", "Malibu"): "limousine", ("Chevrolet", "Nubira"): "limousine",
    ("Chevrolet", "Volt"): "hatchback", ("MG", "Cyberster"): "cabrio", ("MG", "MG3"): "hatchback", ("MG", "MG4"): "hatchback",
    ("MG", "TF"): "cabrio", ("Subaru", "BRZ"): "coupe", ("Subaru", "Impreza"): "hatchback", ("Subaru", "Legacy"): "limousine",
    ("Subaru", "Levorg"): "estate", ("Subaru", "WRX STI"): "limousine", ("Jaguar", "F-Type"): "coupe", ("Jaguar", "XE"): "limousine",
    ("Jaguar", "XF"): "limousine", ("Jaguar", "XJ"): "limousine", ("Jaguar", "XK"): "coupe", ("Chrysler", "300C"): "limousine",
    ("Chrysler", "PT Cruiser"): "hatchback", ("Chrysler", "Sebring"): "limousine", ("BYD", "DOLPHIN"): "hatchback",
    ("BYD", "DOLPHIN SURF"): "hatchback", ("BYD", "SEAL"): "limousine", ("BYD", "SEAL 6"): "limousine",
    ("DS", "DS3"): "hatchback", ("DS", "DS4"): "hatchback", ("DS", "DS5"): "hatchback", ("DS", "DS9"): "limousine",
    ("DS", "Nº8"): "suv",
})
# B61 new brands, wave 3 (owner 2026-10-22).
SUV_MODELS |= {(m, x) for m in ("Ssangyong", "KGM") for x in ("Actyon", "Korando", "REXTON", "Rexton", "Tivoli", "Torres", "Kyron", "XLV")} | {
    ("Maserati", "Levante"), ("Tesla", "Model X"), ("Tesla", "Model Y"), ("Smart", "#3"), ("Infiniti", "EX"), ("Infiniti", "FX"),
    ("Infiniti", "QX30"), ("Infiniti", "QX50"), ("Infiniti", "QX70"), ("Infiniti", "QX56"), ("Cadillac", "Escalade"),
    ("Cadillac", "SRX"), ("Leapmotor", "C10"),
}
PICKUP_MODELS |= {("Ssangyong", "MUSSO"), ("KGM", "Musso"), ("Isuzu", "D-Max")}
VAN_MODELS |= {("Ssangyong", "Rodius"), ("Lancia", "MUSA"), ("Lancia", "Voyager"), ("Lancia", "Phedra")}
DEFAULT_TYPE.update({
    ("Maserati", "Ghibli"): "limousine", ("Maserati", "Quattroporte"): "limousine", ("Maserati", "GranCabrio"): "cabrio",
    ("Maserati", "Granturismo"): "coupe", ("Tesla", "Model 3"): "limousine", ("Tesla", "Model S"): "limousine",
    ("Smart", "ForFour"): "hatchback", ("Smart", "ForTwo"): "hatchback", ("Infiniti", "G"): "limousine", ("Infiniti", "M"): "limousine",
    ("Infiniti", "Q30"): "hatchback", ("Infiniti", "Q50"): "limousine", ("Infiniti", "Q60"): "coupe", ("Infiniti", "Q70"): "limousine",
    ("Lancia", "Delta"): "hatchback", ("Lancia", "Ypsilon"): "hatchback", ("Lancia", "Thema"): "limousine",
    ("Cadillac", "CTS"): "limousine", ("Cadillac", "BLS"): "limousine", ("Cadillac", "STS"): "limousine",
    ("Abarth", "500"): "hatchback", ("Abarth", "Punto Evo"): "hatchback", ("Alpine", "A110"): "coupe",
})
# B61 new brands, wave 4 (owner 2026-10-23): what autocentrum.pl lacks, from ultimatespecs.
SUV_MODELS |= {("Polestar", "3"), ("Polestar", "4"), ("Genesis", "GV60"), ("Genesis", "GV70"), ("Genesis", "GV80"),
               ("Lynk&Co", "01"), ("Lynk&Co", "02"), ("Lynk&Co", "08"), ("XPENG", "G6"), ("XPENG", "G9"), ("NIO", "EL6"),
               ("NIO", "EL7"), ("NIO", "EL8"), ("Zeekr", "X"), ("Zeekr", "7X"), ("GWM", "Wey 03"), ("GWM", "Wey 05"),
               ("Seres", "3"), ("Seres", "5"), ("DFSK", "Seres 3"), ("DFSK", "Seres 5"), ("INEOS", "Grenadier"),
               ("Aiways", "U5"), ("VinFast", "VF6"), ("VinFast", "VF7"), ("VinFast", "VF8"), ("VinFast", "VF9")} | {
    # From the ADAC catalog (tools/crawl-adac-models.py).
    ("DFSK", m) for m in ("Fengon 5", "Fengon 500", "Fengon 580", "Fengon 600", "Fengon 7", "Fengon E5")} | {
    ("BAIC", m) for m in ("Beijing X35", "Beijing X55", "Beijing X75", "BJ30", "BJ40", "BJ60")} | {
    ("GWM", "HAVAL H6"), ("GWM", "HAVAL Jolion Pro"), ("Zeekr", "9X"), ("Geely", "E5"), ("Geely", "Starray EM-i"),
    ("Hongqi", "E-HS9"), ("Hongqi", "HS5"), ("Maxus", "Euniq 6")}
VAN_MODELS |= {("Maxus", "Mifa 9"), ("Maxus", "Euniq 5")}
PICKUP_MODELS |= {("Maxus", "T60 MAX"), ("Maxus", "T90"), ("Maxus", "eTerron 9")}
DEFAULT_TYPE.update({
    ("Polestar", "1"): "coupe", ("Polestar", "2"): "limousine", ("Genesis", "G70"): "limousine", ("Genesis", "G80"): "limousine",
    ("Genesis", "G90"): "limousine", ("XPENG", "P7"): "limousine", ("NIO", "ET5"): "limousine", ("NIO", "ET7"): "limousine",
    ("GWM", "Ora 03"): "hatchback", ("GWM", "Ora 07"): "limousine", ("ORA", "Funky Cat"): "hatchback", ("Lucid", "Air"): "limousine",
    ("Polestar", "5"): "limousine", ("Hongqi", "H9"): "limousine",
})
# Vans that also come as 2-3 seat panel vans and 8-9 seat buses.
BIG_VANS = {("Ford", "Transit"), ("Ford", "Transit Custom"), ("Ford", "Tourneo Custom"), ("Ford", "Econoline"), ("Mercedes-Benz", "Vito"),
            ("Mercedes-Benz", "V"), ("Mercedes-Benz", "Viano"), ("Mercedes-Benz", "Sprinter"), ("Mercedes-Benz", "EQV"), ("Peugeot", "Boxer"),
            ("Peugeot", "Expert"), ("Peugeot", "Traveller"), ("Renault", "Master"), ("Toyota", "Proace (Verso)"), ("Toyota", "Hiace"),
            ("Volkswagen", "Crafter"), ("Volkswagen", "ID. Buzz"), ("Hyundai", "H-1"), ("Opel", "Movano"), ("Opel", "Vivaro"),
            ("Nissan", "Interstar"), ("Nissan", "Primastar"), ("Citroen", "Jumper"), ("Citroen", "Jumpy"), ("Citroen", "SpaceTourer"),
            ("Kia", "PV5"), ("Kia", "Carnival"), ("Hyundai", "STARIA"), ("Fiat", "Ducato"), ("Fiat", "Scudo")}
# Hatchbacks sold with 5 doors only (the rest: 3 or 5 unless the name says).
FIVE_DOOR_HATCHES = {("Volkswagen", "Golf"), ("Volkswagen", "Polo"), ("Ford", "Focus"), ("Toyota", "Auris"), ("Volvo", "V40"),
                     ("Renault", "Megane"), ("Skoda", "Fabia"), ("Peugeot", "308"), ("BMW", "1")}
SEVEN_SEATS = ("q7", "x5", "xc90", "kodiaq", "5008", "s-max", "grand c max", "grand scenic", "touran", "allspace", "gle",
               "galaxy", "sharan", "espace", "x7", "gls", "land cruiser", "highlander", "previa", "sienna", "sequoia", "tayron",
               "rifter", "tourneo connect", "caddy", "kangoo", "ex90", "eqb", "glb", "verso", "carens", "sorento", "santa fe",
               "zafira", "alhambra", "tarraco", "cx-9", "cx-80", "x-trail", "pathfinder", "grand c4", "berlingo",
               "evalia", "ev9", "ioniq 9", "discovery", "lodgy", "jogger", "freemont", "pilot", "odyssey", "ulysse", "grandis",
               "outlander", "doblo", "durango", "grand caravan", "journey", "captiva", "orlando", "tahoe", "suburban",
               "pacifica", "voyager", "tribeca", "aspen", "tang", "rodius", "rexton", "escalade", "musa", "phedra")
# Seven-seaters whose name is also some other car's generation code ("C8" = Audi A6/A7 C8).
SEVEN_SEAT_MODELS = {("Citroen", "C8"), ("NIO", "EL8"), ("VinFast", "VF9"), ("Genesis", "GV80"), ("DFSK", "Fengon 600"),
                     ("DFSK", "Fengon 7"), ("DFSK", "Fengon E5"), ("BAIC", "BJ60"), ("Hongqi", "E-HS9"), ("Maxus", "Mifa 9"),
                     ("Zeekr", "9X")}


# Estate names in the body list (2026-12-23): «Sports Tourer», «Sportstourer», «Country Tourer», «Tourer»,
# «Grandtour», «Sport Turismo» were read as hatchback or sedan (Astra, Insignia, Leon, Megane, C5, Civic,
# Panamera, ID.7). «Gran Tourer», «Active Tourer» are vans and are caught above.
ESTATE_WORDS = (r"avant|variant|touring|estate|\bsw\b|combi|kombi|grand ?tour(?!er)|sports? ?tourer|country tourer"
                r"|\btourer\b|sport turismo|sport tourismo|sportbreak|break|wagon|allroad|alltrack|station"
                r"|all[- ]terrain|scout|rxh")


# Bodies sold after the facelift that the source lists only before it (2026-12-24, same trap as Arteon Shooting Brake):
# the form showed «Kombi» of a 2024+ Golf Variant as unavailable. Copied from the pre-facelift row of the generation.
FACELIFT_BODIES = {
    ("Volkswagen", "Golf", "Golf VIII"): "estate",
    ("Toyota", "Corolla", "E21"): "limousine",
    ("Ford", "Focus", "Mk4"): "limousine",
    ("Ford", "Mustang", "Mustang VI"): "coupe",
    ("Audi", "TT", "8S"): "cabrio",
    ("Opel", "Astra", "Astra J"): "limousine",
}


def body_of(brand, model, name):
    """(types, doors from, doors to, seats from, seats to, sliding) of one body name."""
    n = name.lower().replace("é", "e")
    key = (brand, model)
    types = None
    if re.search(r"cabrio|convertible|roadster|spider|spyder|\bcc\b", n):
        types = ["cabrio"]
    elif key in PICKUP_MODELS or re.search(r"pick-?up|skrzyniow|podw[oó]jna kabina|double cab", n):
        types = ["pickup"]
    elif key in VAN_MODELS and not (model == "Scenic" and re.search(r"scenic 5", n)):
        types = ["van_minibus"]
    elif "sportsvan" in n or "gran tourer" in n or "active tourer" in n:
        types = ["van_minibus"]
    elif model == "5008" and not re.search(r"5008 (ii|iii|2021)", n):
        types = ["van_minibus"]
    elif key in SUV_MODELS or (model == "Scenic"):
        types = ["suv"]
    elif re.search(r"\bsuv\b|crossover|off-?roader|terenowy|outdoor", n):
        types = ["suv"]
    elif re.search(r"minivan|mikrovan|\bmpv\b|furgon|kombivan|\btepee\b|\bkabina\b|platforma|\bvan\b", n):
        types = ["van_minibus"]
    elif re.search(r"liftback|fastback", n):
        types = ["limousine"]
    elif "gran coupe" in n:
        types = ["coupe", "limousine"]
    elif "shooting brake" in n:
        types = ["estate"]
    elif "coupe" in n:
        types = ["coupe", "limousine"] if model == "CLA" else ["coupe"]
    elif "grand tourer" in n:
        # Audi e-tron GT, Porsche Taycan: autocentrum calls the four-door «Grand Tourer» — not an estate.
        types = ["limousine"]
    elif "cross turismo" in n:
        types = ["estate"]
    elif re.search(ESTATE_WORDS, n) or (brand in ("Seat", "Cupra") and re.search(r"\bst\b", n)):
        # Before «GT»: «Kombi GT», «508 SW GT» are estates (2026-12-23, after Arteon Shooting Brake).
        types = ["estate"]
    elif re.search(r"gran turismo|\bgt\b", n):
        types = ["limousine"]
    elif re.search(r"sedan|limousine|saloon", n):
        types = ["limousine"]
    elif re.search(r"\b[35][- ]?doors?\b|[35]doors|hatchback|sportback", n):
        types = ["hatchback"] if not (model in ("A5",) and "sportback" in n) else ["limousine"]
    elif model == "Camry" and "solara" in n:
        types = ["coupe"]
    else:
        default = DEFAULT_TYPE.get(key, "")
        types = default.split("+") if default else []
    if model == "A5" and "sportback" in n:
        types = ["limousine"]
    if model == "A3" and "sportback" in n:
        types = ["hatchback"]
    # Doors (the form's 2/3, 4/5, 6/7).
    if re.search(r"\b3[- ]?doors?\b|3doors|3 door", n):
        doors = (3, 3)
    elif re.search(r"\b5[- ]?doors?\b|5doors|5 door|sportback|allstreet", n):
        doors = (5, 5)
    elif types == ["cabrio"]:
        doors = (2, 2)
    elif types == ["coupe"]:
        doors = (2, 3)
    elif types == ["hatchback"]:
        if key in FIVE_DOOR_HATCHES:
            doors = (5, 5)
        elif model == "A3" and not re.search(r"allstreet", n):
            doors = (3, 3)
        else:
            doors = (3, 5)
    elif types == ["van_minibus"]:
        doors = (4, 5)
    elif not types:
        doors = (2, 5)
    else:
        doors = (4, 5)
    # Seats: 5, coupes and cabrios 4, the 7-seaters up to 7, vans 2-9.
    if model in ("T6", "Trafic") or key in BIG_VANS:
        seats = (2, 9)
    elif key in SEVEN_SEAT_MODELS or any(word in n or word == model.lower() for word in SEVEN_SEATS):
        seats = (5, 7)
    elif types and set(types) <= {"coupe", "cabrio"}:
        seats = (2, 4)
    else:
        seats = (4, 5)
    sliding = 1 if model in ("T6", "Trafic") or "grand c max" in n else 0
    return types, doors[0], doors[1], seats[0], seats[1], sliding


def with_autocentrum(types, doors, seats, ac_doors, ac_seats):
    """Doors and seats of a body from autocentrum.pl (columns "Двери"/"Места", "5" or "3/5";
    tools/autocentrum.py). Doors replace a guess (a range body_of could not narrow); seats only
    widen ours: autocentrum names one seat count per body and misses the 7-seat options
    (Kodiaq, XC90), and its cargo vans (2-3 seats) are not the passenger bodies."""
    door_values = [int(v) for v in ac_doors.split("/") if v]
    if door_values and doors[0] != doors[1]:
        doors = (min(door_values), max(door_values))
    seat_values = [int(v) for v in ac_seats.split("/") if v and (int(v) > 3 or "van_minibus" in types)]
    if seat_values:
        seats = (min(seats[0], *seat_values), max(seats[1], *seat_values))
    return doors[0], doors[1], seats[0], seats[1]


def clean_names(items, model_names):
    """'Advance, Pro Line (Бенилюкс)' -> ['Advance', 'Pro Line']; body types and base trims out."""
    out = []
    for item in items:
        if "кузов" in item:
            continue
        text = re.sub(r"\s*\([^)]*\)", "", item).strip()
        for part in re.split(r",\s*|\s+/\s+", text):
            part = part.strip(" .")
            if not part or part.lower() in BASE_TRIMS or part.lower() in model_names:
                continue
            if part not in out:
                out.append(part)
    return out


def main():
    with open(os.path.join(ROOT, "data", "model-generations.json"), encoding="utf8") as handle:
        generations = json.load(handle)
    label_to_model = {(m["brand"], m["label"]): m["model"] for m in generations["models"]}
    # Models only autocentrum.pl covers (B61 stage 6) and, wave 4, only ultimatespecs or the ADAC catalog
    # (tools/crawl-ultimatespecs-models.py, tools/crawl-adac-models.py): the catalog model they stand for.
    for name in ("autocentrum-models.json", "ultimatespecs-primary.json", "adac-primary.json"):
        path = os.path.join(ROOT, "data", name)
        if os.path.exists(path):
            with open(path, encoding="utf8") as handle:
                label_to_model.update({(m["brand"], m["label"]): m["mobile"] for m in json.load(handle)["models"]
                                       if m.get("primary") and (m["brand"], m["label"]) not in label_to_model})

    models = {}
    with open(os.path.join(ROOT, "data", "model-engines.csv"), encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle, delimiter=";"):
            model = label_to_model.get((row["Марка"], row["Модель"]))
            if model is None:
                continue
            key = f"{row['Марка']}|{model}"
            entry = models.setdefault(key, {"gens": {}, "versions": {}, "bodies": set()})
            start, end = years(row["Годы (проверено)"])
            phase_text = row["Этап"]
            body_lift = re.match(r"рестайлинг \((\d{4})\)", phase_text)
            phase = "all" if body_lift else PHASES.get(phase_text, "all")
            gen_key = (row["Поколение"], start, end)
            gen = entry["gens"].setdefault(gen_key, {"code": row["Поколение"], "phase": phase, "from": start, "to": end,
                                                     "mobile": row["Модель mobile.de"], "lift": None})
            if body_lift:
                year = int(body_lift.group(1))
                gen["lift"] = year if gen["lift"] is None else min(gen["lift"], year)
            # Facelift year autocentrum gives where the versions cannot be split (tools/autocentrum.py).
            if row.get("Рестайлинг, год") and phase == "all" and gen["lift"] is None:
                gen["lift"] = int(row["Рестайлинг, год"])
            # Else Wikipedia's (tools/collect-facelifts-wiki.py, B61 2026-10-21): the year only, versions not split.
            # A year checked by hand (data/model-facelifts-manual.json, 2026-10-22) wins; "year": null = no facelift.
            manual = FACELIFTS_MANUAL.get(f"{key}|{row['Поколение']}")
            wiki_lift = FACELIFTS.get(f"{key}|{row['Поколение']}")
            lift_year = manual["year"] if manual else (wiki_lift["year"] if wiki_lift and wiki_lift.get("accepted") else None)
            if lift_year and phase == "all" and gen["lift"] is None and start < lift_year < (end or 2100):
                gen["lift"] = lift_year
            types, doors_from, doors_to, seats_from, seats_to, sliding = body_of(row["Марка"], model, row["Кузов"])
            doors_from, doors_to, seats_from, seats_to = with_autocentrum(
                types, (doors_from, doors_to), (seats_from, seats_to), row.get("Двери", ""), row.get("Места", ""))
            entry["bodies"].add((gen_key, tuple(types), doors_from, doors_to, seats_from, seats_to, sliding))
            fuel = FUELS.get(row["Топливо"], "petrol")
            # The year the mild hybrid starts (tools/mild_hybrids.py; 0 = none): the excise and the lists
            # count a car of that year or later as a hybrid.
            mild = int(row.get("Мягкий гибрид с") or 0) if row["Топливо: примечание"].startswith("мягкий") else 0
            # Negative: the same engine was also sold without it (the ad has to say it; no lower excise by itself).
            if mild and "бывает и без него" in row["Топливо: примечание"]:
                mild = -mild
            # The portals file a mild hybrid under petrol / diesel (owner 2026-10-11): so do the page's lists.
            if mild:
                fuel = {"hybrid_petrol": "petrol", "hybrid_diesel": "diesel"}.get(fuel, fuel)
            # A version neither Poland (autocentrum) nor Germany (ADAC) sells is not an engine of the page's lists:
            # it goes under the line with the other values; the generation and the table keep it (owner 2026-10-23).
            if row.get("Рынок", "").startswith("нет"):  # or a hand check: not sold in the EU / in that phase
                continue
            version = (gen_key, fuel, int(row["Объём, см³"] or 0), int(row["Мощность, л.с."] or 0),
                       int(row["Мощность, кВт"] or 0), GEARBOX.get(row["Коробка"], ""),
                       DRIVE.get(row["Привод"], ""), mild, token(row["Марка"], row["Версия"]))
            # The same engine in several bodies (Tiguan and Tiguan Allspace, Land Cruiser 3- and 5-door): all counts.
            found = entry["versions"].setdefault(version, [set(), None, None, False])
            found[0].update(int(v) for v in row.get("Места", "").split("/") if v)
            # Years of the version itself (stage 28, tools/version_years.py): the widest of its rows.
            v_from, v_to = years(row.get("Годы версии") or row["Годы (проверено)"])
            if v_from:
                found[1] = v_from if found[1] is None else min(found[1], v_from)
            found[3] = found[3] or v_to is None
            if v_to:
                found[2] = v_to if found[2] is None else max(found[2], v_to)

    with open(os.path.join(ROOT, "data", "model-trims.json"), encoding="utf8") as handle:
        trims = json.load(handle)["rows"]

    out = {}
    for key, entry in models.items():
        gens = sorted(entry["gens"].values(), key=lambda g: (g["from"] or 0, g["to"] or 9999), reverse=True)
        index = {(g["code"], g["from"], g["to"]): i for i, g in enumerate(gens)}
        versions = sorted(
            [index[v[0]], *v[1:], "/".join(map(str, sorted(seats))), v_from, None if open_end else v_to]
            for v, (seats, v_from, v_to, open_end) in entry["versions"].items()
        )
        brand, model = key.split("|", 1)
        names = {model.lower(), brand.lower(), "golf", "passat", "polo", "tiguan", "t-roc", "q3", "multivan", "s-class"}
        model_trims = []
        for row in trims:
            if row["brand"] != brand or row["model"] != model:
                continue
            start, end = years(row["years"])
            model_trims.append([start, end, clean_names(row["trims"], names), clean_names(row["sport"], names),
                                clean_names(row["special"], names)])
        for code, wanted in ((k[2], v) for k, v in FACELIFT_BODIES.items() if k[:2] == (brand, model)):
            for lifted in [k for k, g in entry["gens"].items() if g["code"] == code and g["phase"] == "fl"]:
                entry["bodies"] |= {(lifted, *b[1:]) for b in set(entry["bodies"])
                                    if wanted in b[1] and entry["gens"][b[0]]["code"] == code and entry["gens"][b[0]]["phase"] == "pre"}
        bodies = sorted([index[b[0]], list(b[1]), *b[2:]] for b in entry["bodies"])
        out[key] = {
            "gens": [[g["code"], g["phase"], g["from"], g["to"], g["mobile"], g["lift"]] for g in gens],
            "versions": versions,
            "trims": model_trims,
            "bodies": bodies,
        }

    # One file per brand (src/model-specs/<brand>.js), loaded only when that brand is chosen,
    # plus a small index the page always loads (owner 2026-10-05: do not weigh the page down).
    folder = os.path.join(ROOT, "src", "model-specs")
    os.makedirs(folder, exist_ok=True)
    for name in os.listdir(folder):
        if name.endswith(".js"):
            os.remove(os.path.join(folder, name))
    brands = {}
    for key in sorted(out):
        brands.setdefault(key.split("|", 1)[0], {})[key] = out[key]
    index = {"generatedAt": datetime.date.today().isoformat(),
             "source": "ultimatespecs.com + autocentrum.pl (engines), European sources (trims) - docs/MODEL-ENGINES.md, "
                       "docs/MODEL-AUTOCENTRUM-CHECK.md, docs/MODEL-TRIMS.md",
             "brands": {}}
    total = 0
    for brand, data in brands.items():
        file = re.sub(r"[^a-z0-9]+", "-", brand.lower()).strip("-") + ".js"
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        total += len(text)
        with open(os.path.join(folder, file), "w", encoding="utf8") as handle:
            handle.write("/* Generated by tools/build-model-specs.py. Do not hand-edit. */\n")
            handle.write("window.AUTOGOOD_MODEL_SPECS_LOADED = window.AUTOGOOD_MODEL_SPECS_LOADED || {};\n")
            handle.write(f"window.AUTOGOOD_MODEL_SPECS_LOADED[{json.dumps(brand)}] = {text};\n")
        index["brands"][brand] = {"file": file, "v": hashlib.sha1(text.encode("utf8")).hexdigest()[:10],
                                  "models": [key.split("|", 1)[1] for key in data]}
    with open(os.path.join(folder, "index.js"), "w", encoding="utf8") as handle:
        handle.write("/* Generated by tools/build-model-specs.py. Do not hand-edit. Brand files load on demand. */\n")
        handle.write(f"window.AUTOGOOD_MODEL_SPECS_INDEX = {json.dumps(index, ensure_ascii=False, separators=(',', ':'))};\n")
    print(f"models={len(out)} versions={sum(len(m['versions']) for m in out.values())} brands={len(brands)} "
          f"bytes={total} largest={max(len(json.dumps(d, separators=(',', ':'))) for d in brands.values())}")

if __name__ == "__main__":
    main()
