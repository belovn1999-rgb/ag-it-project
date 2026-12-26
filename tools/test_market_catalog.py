"""python3 -m unittest tools.test_market_catalog  (or: python3 tools/test_market_catalog.py)"""

import importlib.util
import json
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("market", os.path.join(HERE, "build-market-catalog.py"))
market = importlib.util.module_from_spec(spec)
spec.loader.exec_module(market)

FUELS = {"petrol", "diesel", "lpg", "hybrid_petrol", "hybrid_diesel", "electric", "plugin"}
BODIES = {"limousine", "estate", "suv", "hatchback", "coupe", "cabrio", "van_minibus", "pickup", "other"}


def row(**values):
    base = {"Марка": "Kia", "Модель": "Sportage", "Название (родное)": "스포티지", "Поколение": "NQ5", "Годы": "2021–",
            "Версия": "1.6 T", "Топливо": "бензин", "Объём, см³": "1598", "Мощность, л.с.": "180", "Мощность, кВт": "132",
            "Коробка": "7DCT", "Привод": "2WD/AWD", "Рынок": "KR",
            "Фазы (рестайлинги)": "до рестайлинга 2021-07 – 2024-11; рестайлинг 2024-11 – н. в.",
            "Фаза версии": "до рестайлинга", "Годы мотора": "2021-07 – 2024-11"}
    base.update(values)
    return base


class Parsing(unittest.TestCase):
    def test_gearbox(self):
        self.assertEqual(market.boxes("7DCT"), ["a"])
        self.assertEqual(market.boxes("6MT/6AT"), ["m", "a"])
        self.assertEqual(market.boxes("5挡手动变速器（5MT）"), ["m"])
        self.assertEqual(market.boxes("8AT（爱信8挡手自一体变速箱）"), ["a"])
        self.assertEqual(market.boxes("无级变速器（CVT）"), ["a"])
        self.assertEqual(market.boxes(""), [""])

    def test_drive(self):
        self.assertEqual(market.drives("2WD/AWD", "Sportage"), ["f", "4"])
        self.assertEqual(market.drives("2WD/AWD", "Sierra"), ["4"])  # 2WD of another car may be rear drive
        self.assertEqual(market.drives("FWD (4WD с 2012-07)", "Santa Fe"), ["f", "4"])
        self.assertEqual(market.drives("", "H6"), [""])

    def test_notes_limit_gearbox_and_drive(self):
        text = "6MT/6AT (pre-facelift), 8AT (facelift)"
        self.assertEqual({b for b, _, _ in market.combos(text, "FWD/AWD", "Tucson", "pre", (2015, 2018))}, {"m", "a"})
        self.assertEqual({b for b, _, _ in market.combos(text, "FWD/AWD", "Tucson", "fl", (2018, 2020))}, {"a"})
        km = market.combos("6MT/4AT (4WD — 6MT)", "FWD/4WD", "Sportage", "pre", (2004, 2007))
        self.assertEqual({(b, d) for b, d, _ in km}, {("m", "f"), ("a", "f"), ("m", "4")})
        xm = "FWD (4WD с 2012-07)"
        self.assertEqual([d for _, d, _ in market.combos("6AT", xm, "Sorento", "pre", (2009, 2012))], ["f"])
        self.assertEqual([(d, s) for _, d, s in market.combos("6AT", xm, "Sorento", "fl", (2012, 2014))],
                         [("f", (2012, 2014)), ("4", (2012, 2014))])

    def test_years(self):
        self.assertEqual(market.years("2021–"), (2021, None))
        self.assertEqual(market.years("2010–2015"), (2010, 2015))
        self.assertEqual(market.years("2026-01 – н. в."), (2026, None))
        self.assertEqual(market.years("Revealed 10 July 2026; production 2026–present"), (2026, None))
        self.assertEqual(market.years("Production 2011–2020; introduced at the 2011 show"), (2011, 2020))

    def test_names_and_bodies(self):
        self.assertEqual(market.gen_code("H6", "Third generation (2020)"), "H6 III")
        self.assertEqual(market.gen_code("Preface", "FS21 (Preface L Plus; 2026)"), "Preface FS21")
        self.assertEqual(market.gen_code("K3", "K3 YD"), "K3 YD")
        for name, market_name, sold in (("1.5T PHEV (Thailand)", "global", False), ("2.0L e:HEV Europe/China", "global", True),
                                        ("Hi4 AWD (Pakistan launch)", "global", False), ("2.4L K24", "global", True)):
            self.assertEqual(not market.exported({"Версия": name, "Рынок": market_name}), sold, name)
        self.assertEqual(market.body_types("SUV, coupe SUV (H6S / H6 GT)"), ["suv"])
        self.assertEqual(market.seat_span("suv 5 дв., 5/7 мест; suv 5 дв., 6 мест"), (5, 7))
        self.assertIsNone(market.seat_span("suv 5 дв., ? мест"))


class Spec(unittest.TestCase):
    def test_phases_split_the_generation_and_keep_the_engine_in_its_phase(self):
        built = market.model_spec("Sportage", [row()])
        self.assertEqual([g[:4] for g in built["gens"]],
                         [["Sportage NQ5", "fl", 2024, None], ["Sportage NQ5", "pre", 2021, 2024]])
        self.assertEqual({v[0] for v in built["versions"]}, {1})
        self.assertEqual(sorted(v[6] for v in built["versions"]), [""])  # no source for «2WD/AWD»

    def test_field_is_proven_only_when_every_source_row_is(self):
        proven = row(**{"Подтверждение: мотор": "подтверждено: Википедия + прайс-лист"})
        single = row(**{"Версия": "1.6 T other", "Подтверждение: мотор": "одна база: Википедия"})
        built = market.model_spec("Sportage", [proven, single])
        self.assertEqual({p["engine"] for p in built["proof"]}, {False})
        self.assertEqual(built["proof"][0]["names"], ["1.6 T", "1.6 T other"])

    def test_one_source_leaves_power_gearbox_and_drive_blank(self):
        one = {f"Подтверждение: {f}": "одна база: Википедия" for f in ("мотор", "мощность", "коробка", "привод")}
        built = market.model_spec("Sportage", [row(**dict(one, **{"Привод": "AWD"}))])
        self.assertEqual(built["versions"][0][2:7], [1598, 0, 0, "", ""])
        self.assertEqual(built["proof"][0]["engine"], False)

    def test_two_sources_or_the_makers_list_keep_the_value(self):
        known = {"Подтверждение: мощность": "подтверждено: Википедия + прайс-лист",
                 "Подтверждение: коробка": "одна база: прайс-лист", "Подтверждение: привод": "подтверждено: Википедия + EEA",
                 "Привод": "AWD"}
        self.assertEqual(market.model_spec("Sportage", [row(**known)])["versions"][0][3:7], [180, 132, "a", "4"])
        # «2WD/AWD»: the second source does not say which of them it matched.
        known["Привод"] = "2WD/AWD"
        self.assertEqual({v[6] for v in market.model_spec("Sportage", [row(**known)])["versions"]}, {""})

    def test_a_hybrid_has_power_only_as_a_makers_system_figure(self):
        hybrid = row(**{"Топливо": "гибрид", "Мощность, л.с.": "235", "Подтверждение: мощность": "подтверждено: Википедия + прайс-лист"})
        self.assertEqual(market.model_spec("Sportage", [hybrid])["versions"][0][3], 0)
        lists = {("Kia", "Sportage", "NQ5"): [(2022, None, [["hev", 1598, [180, 235], ["a"], ["2WD"], 235]])]}
        self.assertEqual(market.model_spec("Sportage", [hybrid], lists=lists)["versions"][0][3], 235)

    def test_unknown_seats_give_no_body_entry(self):
        built = market.model_spec("Sportage", [row(**{"Кузов": "SUV", "Кузов, двери, места": "suv 5 дв., ? мест"})])
        self.assertEqual(built["bodies"], [])
        self.assertEqual(built["notes"]["bodies_without_seats"], [{"gen": "Sportage NQ5", "types": ["suv"]}])

    def test_export_rows_are_not_in_the_china_market(self):
        self.assertTrue(market.exported({"Рынок": "global", "Версия": "Export 1.5L"}))
        self.assertFalse(market.exported({"Рынок": "global", "Версия": "1.5T"}))
        self.assertTrue(market.exported({"Рынок": "EU", "Версия": "1.5T"}))

    def test_imported_cars_come_from_the_import_file(self):
        rows = market.import_rows([{"Марка": "BMW", "Модель": "5", "Поколение": "G60", "Годы версии": "2023–", "Топливо": "petrol",
                                    "Объём, см³": "1998", "Коробка": "8AT", "Привод": "RWD"}])
        files = market.build("korea", [("BMW", "5", [])], {"korea": [], "korea_import": rows})
        self.assertEqual(files["bmw.json"]["models"]["5"]["versions"][0][1:4], ["petrol", 1998, 0])


class Files(unittest.TestCase):
    """The committed catalog is what the builder makes today, and the platform can read it."""

    def files(self, folder):
        for market_name in market.FIRST:
            for name in sorted(os.listdir(os.path.join(folder, market_name))):
                with open(os.path.join(folder, market_name, name), encoding="utf-8") as f:
                    yield market_name, name, f.read()

    def test_committed_files_are_up_to_date(self):
        with tempfile.TemporaryDirectory() as out:
            market.main(out)
            self.assertEqual(list(self.files(out)), list(self.files(market.OUT)))

    def test_keys_the_portals_join_on_do_not_move(self):
        """A failure here means «Азия: порталы» must be told before the change goes to main."""
        found = set()
        for _, name, text in self.files(market.OUT):
            if name != "index.json":
                for spec_ in json.loads(text)["models"].values():
                    found.update(spec_["keys"])
        for key in ("Kia > Sportage > NQ5", "Kia > Sorento > MQ4", "Kia > Seltos > SP2", "Hyundai > Tucson > NX4",
                    "Hyundai > Santa Fe > TM", "Geely > Preface > FS11 (first generation)",
                    "Geely > Xingyue L > KX11 (first generation)", "Geely > Coolray > SX11 (first generation)",
                    "Changan > CS75 Plus > first generation (2013 debut, CS75)",
                    "Haval > H6 > Third generation (2020)"):
            self.assertIn(key, found)

    def test_shape(self):
        for market_name, name, text in self.files(market.OUT):
            self.assertNotIn("autogood", text.lower(), name)
            data = json.loads(text)
            if name == "index.json":
                for make, entry in data["makes"].items():
                    self.assertTrue(os.path.exists(os.path.join(market.OUT, market_name, entry["file"] + ".json")), make)
                continue
            for model, spec_ in data["models"].items():
                where = f"{data['make']} {model}"
                self.assertTrue(spec_["native"], where)
                self.assertTrue(spec_["versions"], where)
                self.assertEqual(len(spec_["versions"]), len(spec_["proof"]), where)
                self.assertEqual(len(spec_["keys"]), len(spec_["gens"]), where)
                for key in spec_["keys"]:
                    self.assertEqual(key.split(" > ")[0], data["make"], key)
                    self.assertEqual(len(key.split(" > ")), 3, key)
                for gen in spec_["gens"]:
                    self.assertIn(gen[1], {"all", "pre", "fl", "fl2"}, where)
                    self.assertTrue(gen[2] and (gen[3] is None or gen[2] <= gen[3]), f"{where} {gen}")
                for v, proof in zip(spec_["versions"], spec_["proof"]):
                    for value, field in ((v[3], "power"), (v[4], "power"), (v[5], "gearbox"), (v[6], "drive")):
                        self.assertTrue(not value or proof[field], f"{where} {v}: {field} без второго источника")
                    self.assertEqual(len(v), 12, where)
                    self.assertLess(v[0], len(spec_["gens"]), where)
                    self.assertIn(v[1], FUELS, where)
                    self.assertIn(v[5], {"a", "m", ""}, where)
                    self.assertIn(v[6], {"f", "r", "4", ""}, where)
                    self.assertTrue(v[10] is None or v[11] is None or v[10] <= v[11], f"{where} {v}")
                for body in spec_["bodies"]:
                    self.assertLessEqual(set(body[1]), BODIES, where)
                    self.assertTrue(all(isinstance(x, int) and x > 0 for x in body[2:6]), f"{where} {body}")


# The corrections of the Wikipedia voice.
spec_fixes = importlib.util.spec_from_file_location("asia_fixes", os.path.join(HERE, "asia_fixes.py"))
asia_fixes = importlib.util.module_from_spec(spec_fixes)
spec_fixes.loader.exec_module(asia_fixes)


class Fixes(unittest.TestCase):
    def test_a_corrected_value_is_not_also_counted_as_wikipedia(self):
        status = {"мощность": "подтверждено: Википедия + каталог", "привод": "подтверждено: Википедия + прайс-лист"}
        asia_fixes.demote(status, {"fixed": ["ps"]})
        self.assertEqual(status, {"мощность": "одна база: каталог", "привод": "подтверждено: Википедия + прайс-лист"})

    def test_a_correction_that_finds_nothing_stops(self):
        with self.assertRaises(SystemExit):
            asia_fixes.apply([], "china")


if __name__ == "__main__":
    unittest.main()
