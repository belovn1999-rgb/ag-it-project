// "Rozpoznaj dane": the same client and the same car written in every way we
// have met — separators, labels, order, spaces, dashes. The clients are made up.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { recognizeClient, documentForContract } = require("../src/client-recognition.js");
const { recognizeOrder, recognizeSale } = require("../src/vehicle-recognition.js");
const fixture = (name) => JSON.parse(readFileSync(new URL(`./fixtures/${name}.json`, import.meta.url), "utf8"));

const flatClient = (text) => {
  const got = recognizeClient(text);
  return { ...got, document: got.document.number };
};

test("one client written in 134 ways is always the same client", () => {
  const { want, exceptions, forms } = fixture("client-one-many-forms");
  assert.equal(forms.length, 134);
  for (const { id, text } of forms) {
    const got = flatClient(text);
    for (const [field, value] of Object.entries({ ...want, ...exceptions[id] })) assert.equal(got[field], value, `${id}: ${field}\n${text}`);
  }
});

test("letters the way clients write them", () => {
  for (const { text, want } of fixture("client-letters")) {
    const got = recognizeClient(text);
    const flat = { ...got, document: [got.document.type, got.document.number].filter(Boolean).join(" ") };
    for (const [field, value] of Object.entries(want)) assert.equal(flat[field] || "", value, `${field}\n${text}`);
  }
});

test("the document number is printed as it stands in the field", () => {
  for (const [number, want] of [
    ["ABC123456", "dowód osobisty ABC123456"],
    ["ABC 123 456", "dowód osobisty ABC 123 456"],
    ["ABC-123456", "dowód osobisty ABC-123456"],
    ["45 10 123456", "dowód osobisty 45 10 123456"],
    ["dowód osobisty seria ABC 123456", "dowód osobisty ABC 123456"],
    ["DO: ABC123456", "dowód osobisty ABC123456"],
    ["", ""],
  ]) assert.equal(documentForContract("dowód osobisty", number), want);
  assert.equal(documentForContract("", "ABC123456"), "");
});

const order = (text) => {
  const { vehicle, budget } = recognizeOrder(text);
  return {
    make_model: vehicle.make_model,
    years: vehicle.first_registration,
    mileage: vehicle.mileage_to,
    fuel: vehicle.fuel.join("+"),
    gearbox: vehicle.gearbox.join("+"),
    body: vehicle.body.types.join("+") + (vehicle.body.other ? `: ${vehicle.body.other}` : ""),
    required: vehicle.required_equipment,
    expected: vehicle.expected_equipment,
    budget: budget.total && `${budget.total} ${budget.total_currency}`,
    advance: budget.advance && `${budget.advance} ${budget.advance_currency}`,
  };
};

test("cars and budgets of the order contract (01, 03)", () => {
  for (const { text, want } of fixture("vehicle-recognition-cases").order) assert.deepEqual(order(text), want, text);
});

test("the sold car of contract 02", () => {
  for (const { text, want } of fixture("vehicle-recognition-cases").sale) assert.deepEqual(recognizeSale(text), want, text);
});

test("a client without a car gives no car: birth date, street and company name", () => {
  const got = order("Jan Kowalski ur. 06.07.1999\nul. Mercedesa 2019 m. 4, 20-001 Lublin\nToyota Kowalski sp. z o.o.\njan@bmw.pl");
  assert.deepEqual(Object.values(got).filter(Boolean), []);
});

/* --- random combinations --- */

function random(seed) {
  let state = seed;
  const rnd = (n) => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return Math.floor(state / 65536) % n;
  };
  const pick = (items) => items[rnd(items.length)];
  const shuffle = (items) => {
    const copy = items.slice();
    for (let i = copy.length - 1; i > 0; i -= 1) {
      const j = rnd(i + 1);
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  };
  return { rnd, pick, shuffle };
}

const SEPARATORS = ["\n", "\n\n", ", ", "; ", " - ", " – ", " | ", "\t", " ", " / ", "\n• ", "\r\n"];

test("3 000 random ways to write six facts about a client", () => {
  const { pick, shuffle } = random(2026);
  const clients = [
    ["Adam", "Kalinowski", "", "Słowackiego", "3", "32", "01-234", "Warszawa", "90010112340", "600100205", "DEF123450"],
    ["Anna", "Kowalska", "ul. ", "Kolejowa", "102", "5", "05-092", "Łomianki", "85010112345", "601234567", "ABC123456"],
    ["Katarzyna", "Zielińska", "al. ", "Jerozolimskie", "65", "79", "00-697", "Warszawa", "90020254321", "501222333", "CCK701234"],
    ["Siarhei", "Ivanou", "", "Polna", "8", "12", "61-001", "Poznań", "88030354321", "512345678", "MP1234567"],
    ["Mirosław", "Żółtowski", "ul. ", "Lipowa", "3", "", "20-001", "Lublin", "75121212345", "691000111", "AXE908172"],
    ["Magdalena", "Kaczmarek", "", "Warszawska", "5A", "", "05-082", "Stare Babice", "92050467890", "700800900", "ZT0987654"],
    ["Krzysztof", "Wójcik", "os. ", "Bohaterów Września", "14", "7", "31-621", "Kraków", "81110512345", "888777666", "AYB554433"],
    ["Joanna", "Nowak-Mazur", "", "Jana Pawła II", "21", "8", "15-888", "Białystok", "93040412345", "515616717", "EH7654321"],
  ];
  const spaced = (x) => `${x.slice(0, 3)} ${x.slice(3, 6)} ${x.slice(6)}`;
  const series = (x) => x.match(/^\D+/)[0];
  const digits = (x) => x.replace(/^\D+/, "");
  const names = [(f, l) => `${f} ${l}`, (f, l) => `${l} ${f}`, (f, l) => `${l.toUpperCase()} ${f}`, (f, l) => `Pan ${f} ${l}`, (f, l) => `Imię i nazwisko: ${f} ${l}`, (f, l) => `Klient: ${l} ${f}`, (f, l) => `Imię i nazwisko - ${f} ${l}`, (f, l) => `${f} ${l}`.toUpperCase()];
  const houses = [(h, m) => (m ? `${h}/${m}` : h), (h, m) => (m ? `${h} m. ${m}` : h), (h, m) => (m ? `${h} m ${m}` : h), (h, m) => (m ? `${h} lok. ${m}` : h), (h, m) => (m ? `${h} / ${m}` : h)];
  const addresses = [(s, p, c) => `${s}, ${p} ${c}`, (s, p, c) => `${s} ${p} ${c}`, (s, p, c) => `${p} ${c} ${s}`, (s, p, c) => `${c}, ${s}, ${p}`, (s, p, c) => `Adres: ${s}, ${p} ${c}`, (s, p, c) => `Adres - ${s}, ${p} ${c}`, (s, p, c) => `${s}, ${p}, ${c}`, (s, p, c) => `${s}, ${p.replace("-", " - ")} ${c}`, (s, p, c) => `${s}, ${c} ${p}`, (s, p, c) => `${s}, ${p} ${c}, Polska`];
  const phones = [(x) => `+48 ${spaced(x)}`, (x) => x, (x) => spaced(x).replace(/ /g, "-"), (x) => `tel. ${spaced(x)}`, (x) => `Telefon: +48${x}`, (x) => `tel ${x}`, (x) => `Telefon - ${spaced(x)}`, spaced];
  const pesels = [(x) => `PESEL: ${x}`, (x) => `PESEL ${x}`, (x) => x, (x) => `PESEL - ${x}`, (x) => `pesel:${x}`];
  const documents = [(x) => x, (x) => `${series(x)} ${digits(x)}`, (x) => `${series(x)}-${digits(x)}`, (x) => `dowód osobisty ${x}`, (x) => `Dowód osobisty: ${series(x)} ${digits(x)}`, (x) => `DO: ${x}`, (x) => `seria i numer: ${series(x)} ${digits(x)}`, (x) => `dowód osobisty seria ${series(x)} nr ${digits(x)}`, (x) => `Dow. os. ${x}`, (x) => `nr dowodu ${x}`, (x) => `${series(x)} ${digits(x).slice(0, 3)} ${digits(x).slice(3)}`, (x) => x.toLowerCase()];
  for (let i = 0; i < 3000; i += 1) {
    const [first, last, prefix, street, house, flat, postal, city, pesel, phone, document] = pick(clients);
    const text = shuffle([
      pick(names)(first, last),
      pick(addresses)(`${prefix}${street} ${pick(houses)(house, flat)}`, postal, city),
      pick(phones)(phone),
      pick(pesels)(pesel),
      pick(documents)(document),
      `${first.toLowerCase()}@example.com`,
    ]).join(pick(SEPARATORS));
    const got = flatClient(text);
    const want = { name: `${first} ${last}`, address: `${prefix || "ul. "}${street} ${house}${flat && `/${flat}`}, ${postal} ${city}`, identifier: pesel, phone, document, type: "person", email: `${first.toLowerCase()}@example.com` };
    for (const [field, value] of Object.entries(want)) assert.equal(got[field], value, `${field}\n${text}`);
  }
});

test("3 000 random ways to write a car, a budget and an advance next to a client", () => {
  const { rnd, pick, shuffle } = random(77);
  const P = (x) => String(x).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  const D = (x) => P(x).replace(/ /g, ".");
  const cars = ["BMW X5", "Audi A6 Avant 40 TDI quattro", "Volkswagen Golf VIII 1.5 TSI", "Mercedes-Benz GLC 220d", "Toyota Corolla Touring Sports 1.8", "Peugeot 3008", "Peugeot 2008", "Tesla Model 3", "Mazda CX-5", "Land Rover Discovery Sport", "Skoda Octavia RS", "Volvo XC60 T8", "Fiat 500", "Kia Ceed"];
  const models = [(c) => c, (c) => `Auto: ${c}`, (c) => `Marka i model: ${c}`, (c) => `Samochód - ${c}`, (c) => `Szukam: ${c}`, (c) => `Pojazd ${c}`, (c) => `Marka/model: ${c}`, (c) => `auto ${c}`];
  const range = (a, b) => `${a}-${b}`;
  const from = (a) => `od ${a}`;
  const one = (a) => `${a}`;
  const years = [[(a, b) => `${a}-${b}`, range], [(a, b) => `${a} - ${b}`, range], [(a, b) => `rok ${a}–${b}`, range], [(a) => `Rok: ${a}`, one], [(a, b) => `od ${a} do ${b}`, range], [(a) => `od ${a} roku`, from], [(a) => `${a}+`, from], [(a) => `Rocznik - ${a}`, one], [(a) => `rok prod. ${a}`, one], [(a) => `Pierwsza rejestracja: ${a} i nowszy`, from], [(a) => `${a} r.`, one]];
  const mileages = [(k) => `przebieg do ${P(k)} km`, (k) => `Przebieg: ${k}`, (k) => `do ${k / 1000} tys km`, (k) => `${D(k)} km`, (k) => `Przebieg do: ${P(k)}`, (k) => `przebieg - ${k / 1000} tys. km`, (k) => `max ${k / 1000}k km`, (k) => `Przebieg max: ${D(k)}km`, (k) => `${P(k)}km`, (k) => `przebieg do ${k / 1000} tys.`];
  const fuels = [["diesel", "diesel"], ["Paliwo: benzyna", "benzyna"], ["silnik diesel", "diesel"], ["paliwo - hybryda", "hybryda"], ["benzynowy", "benzyna"], ["Rodzaj paliwa: elektryczny", "elektryk"], ["elektryk", "elektryk"], ["Hybryda plug-in", "hybryda"]];
  const gearboxes = [["automat", "automatyczna"], ["Skrzynia: automatyczna", "automatyczna"], ["skrzynia biegów - manualna", "manualna"], ["manual", "manualna"], ["automatyczna skrzynia biegów", "automatyczna"]];
  const bodies = [["SUV", "inne: SUV"], ["kombi", "kombi"], ["Nadwozie: sedan", "sedan"], ["Typ nadwozia - coupe", "coupe"], ["hatchback", "inne: hatchback"]];
  const budgets = [(b, z) => `budżet ${P(b)} ${z}`, (b, z) => `Budżet: ${b} ${z}`, (b, z) => `budżet do ${b / 1000} tys. ${z}`, (b, z) => `Budżet - ${D(b)},00 ${z}`, (b, z) => `Budżet całkowity: ${P(b)} ${z}`, (b, z) => `Kwota: ${b / 1000} tys ${z}`, (b, z) => `budżet od ${P(b - 10000)} do ${P(b)} ${z}`, (b, z) => `do ${P(b)} ${z}`];
  const advances = [(b, z) => `zaliczka ${P(b)} ${z}`, (b, z) => `Zaliczka: ${b} ${z}`, (b, z) => `zaliczka - ${b / 1000} tys. ${z}`, (b, z) => `Kwota zaliczki: ${P(b)} ${z}`];
  const client = "Jan Kowalski\nul. Prosta 12/4, 00-001 Warszawa\nPESEL 99070613053\nDowód: ABC123456\n600 700 800\njan@example.com";
  for (let i = 0; i < 3000; i += 1) {
    const car = pick(cars);
    const a = 2016 + rnd(5);
    const b = a + 1 + rnd(3);
    const km = (3 + rnd(17)) * 10000;
    const total = (5 + rnd(30)) * 10000;
    const advance = (1 + rnd(9)) * 1000;
    const money = pick(["zł", "PLN", "zł brutto", "EUR", "€", "euro"]);
    const currency = /^(?:EUR|€|euro)/.test(money) ? "EUR" : "PLN";
    const [year, wantYear] = pick(years);
    const [fuel, wantFuel] = pick(fuels);
    const [gearbox, wantGearbox] = pick(gearboxes);
    const [body, wantBody] = pick(bodies);
    const described = [pick(models)(car), ...shuffle([year(a, b), pick(mileages)(km), fuel, gearbox, body, pick(budgets)(total, money), pick(advances)(advance, money)])].join(pick(SEPARATORS.filter((separator) => separator !== " / " && separator !== " – ")));
    const text = rnd(3) ? `${client}\n${described}` : `${described}\n${client}`;
    assert.deepEqual(order(text), { make_model: car, years: wantYear(a, b), mileage: P(km), fuel: wantFuel, gearbox: wantGearbox, body: wantBody, required: "", expected: "", budget: `${P(total)} ${currency}`, advance: `${P(advance)} ${currency}` }, text);
    const got = flatClient(text);
    assert.deepEqual([got.name, got.address, got.identifier, got.phone, got.document], ["Jan Kowalski", "ul. Prosta 12/4, 00-001 Warszawa", "99070613053", "600700800", "ABC123456"], text);
  }
});
