/* Car and money recognised from pasted text — one rule set for the contracts
   that have a "Rozpoznaj dane" box (01/03 pdf.html, 02 umowa-sprzedazy.html).
   The client's data is read by src/client-recognition.js.

   What comes out is always written the same way, whatever the text looked like:
   - make and model: "BMW X5 xDrive 30d" — up to the year, fuel, gearbox or body;
   - years: "2019-2022", "od 2020", "do 2022", "2021";
   - mileage: "150 000" (km) from "150000 km", "150.000", "150 tys. km", "150k";
     of a range — the upper number;
   - money: "150 000" and PLN / EUR from "150 000,00 zł", "80 tys. zł",
     "35 tys. euro"; of a range — the upper number; a share stays "10%";
   - date: "2019-05-12".

   How it reads: line by line, a line is cut at its labels ("Przebieg do:",
   "budżet - ", "rok 2021"); a label alone on its line takes the next line. What
   has no label is read only from lines that talk about a car, so a birth date
   or a street never becomes a year or a model. Equipment ("klimatyzacja
   automatyczna") never becomes a gearbox.

   Loads in the browser (window.AutogoodVehicleRecognition) and in Node (tests). */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./client-recognition.js"));
  else root.AutogoodVehicleRecognition = factory(root.AutogoodClientRecognition);
})(typeof self !== "undefined" ? self : this, function (client) {
  const { fold, CAR_MAKES, COMPANY_SIGNAL } = client;

  /* --- labels --- */

  // [key, labels]; the longest label wins, so "Marka i model" is not "Marka".
  const LABELS = [
    ["makeModel", ["marka i model pojazdu", "marka i model auta", "marka i model", "marka oraz model", "marka/model", "marka / model", "marka, model", "marka model", "model auta", "model pojazdu", "model samochodu", "марка и модель", "марка/модель"]],
    ["make", ["marka", "марка"]],
    ["model", ["model", "модель"]],
    ["marker", ["auto", "pojazd", "samochód", "samochod", "szukam", "szukany pojazd", "szukane auto", "poszukiwany pojazd", "poszukiwane auto", "interesuje mnie", "авто", "автомобиль", "машина", "ищу"]],
    ["firstRegistration", ["data pierwszej rejestracji", "rok pierwszej rejestracji", "pierwsza rejestracja w roku/latach", "pierwsza rejestracja", "data 1. rejestracji", "data 1 rejestracji", "1. rejestracja", "1 rejestracja", "i rejestracja", "wiek (pierwsza rejestracja w roku/latach)"]],
    ["year", ["rok produkcji", "rok prod.", "rok prod", "rok modelowy", "rocznik", "roczniki", "rok", "lata", "wiek", "год выпуска", "год"]],
    ["mileage", ["przebieg do (km)", "przebieg max", "maksymalny przebieg", "max przebieg", "max. przebieg", "przebieg do", "przebieg (km)", "przebieg", "stan licznika", "licznik", "пробег до", "пробег"]],
    ["body", ["typ nadwozia", "rodzaj nadwozia", "nadwozie", "тип кузова", "кузов"]],
    ["fuel", ["rodzaj paliwa", "typ paliwa", "paliwo", "rodzaj silnika", "typ silnika", "silnik", "rodzaj napędu", "napęd", "naped", "топливо", "двигатель"]],
    ["gearbox", ["skrzynia biegów", "skrzynia biegow", "rodzaj skrzyni biegów", "rodzaj skrzyni", "skrzynia", "коробка передач", "коробка"]],
    ["deposit", ["kwota zaliczki", "wysokość zaliczki", "zaliczka", "zadatek", "заличка", "аванс", "депозит", "advance"]],
    ["discount", ["korzyść po negocjacjach", "korzyść", "rabat", "zniżka", "znizka"]],
    ["price", ["cena sprzedaży", "cena pojazdu", "cena auta", "cena", "kwota"]],
    ["budget", ["budżet całkowity", "całkowity budżet", "budżet klienta", "budżet do", "budżet max", "max budżet", "budżet", "budzet calkowity", "budzet", "бюджет"]],
    ["vin", ["numer vin", "nr vin", "vin"]],
    ["inspection", ["data ostatniego badania technicznego", "ostatnie badanie techniczne", "data badania technicznego", "badanie techniczne", "przegląd techniczny", "przegląd", "przeglad"]],
    ["expected", ["dodatkowe oczekiwane wyposażenie", "dodatkowe oczekiwane", "oczekiwane wyposażenie", "wyposażenie oczekiwane", "wyposażenie dodatkowe", "mile widziane", "oczekiwane", "желаемые"]],
    ["required", ["wymagane wyposażenie", "wyposażenie wymagane", "wymagania dodatkowe", "dodatkowe wymagania", "wymagania", "wymagane", "wyposażenie", "wyposazenie", "dodatkowo", "dodatkowe", "opcje", "дополнительно"]],
    // Known, but not ours: they only end the value before them.
    ["skip", ["kolor", "norma euro", "norma emisji", "euro 4", "euro 5", "euro 6", "euro 6d", "euro 7", "moc", "pojemność", "pojemnosc", "liczba miejsc", "liczba drzwi", "uwagi", "link", "kraj", "nr rejestracyjny", "numer rejestracyjny",
      "imię i nazwisko", "imie i nazwisko", "nazwisko i imię", "nazwisko", "imię", "klient", "zleceniodawca", "kupujący", "nabywca", "sprzedający", "firma", "nazwa", "adres zamieszkania", "adres", "ulica", "kod pocztowy", "miejscowość", "miasto", "pesel/nip", "pesel", "nip", "regon", "krs", "telefon", "nr tel.", "nr tel", "tel.", "tel", "e-mail", "email", "mail", "dowód osobisty", "dowód", "dowod", "paszport", "karta pobytu", "seria i numer", "dokument", "data urodzenia", "miejsce urodzenia"]],
  ];
  const LABEL_KEY = new Map(LABELS.flatMap(([key, names]) => names.map((name) => [fold(name), key])));
  const escape = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const LABEL = new RegExp(`(?<![\\p{L}\\d@./-])(${[...LABEL_KEY.keys()].sort((a, b) => b.length - a.length).map(escape).join("|")})(?![\\p{L}\\d]|-\\p{L})`, "gu");
  const SEPARATOR = /^(?:\s*(?:[:=]|[–—]|-(?=\s)|\|))+\s*/;

  /* --- values --- */

  const NUMBER = "(?<![\\d.,\\p{L}])(?:\\d{1,3}(?:[ .]\\d{3})+(?:,\\d{1,2})?|\\d+(?:[.,]\\d+)?)(?!\\d)";
  const THOUSAND = "(?:\\s*(?:tys(?:\\.|iące|iecy|ięcy)?|тыс\\.?|k)(?!\\p{L}))";
  const CURRENCY = "(?:złotych|złote|zł|zlotych|zl|pln|euro|eur|€)";
  const YEAR = "(?<![\\d.,/-])(?:19[5-9]|20[0-4])\\d(?![\\d.,]\\d|\\d|/\\d|\\s*(?:zł|zl|pln|eur|€|km|cm|tys|тыс))";
  const re = (source, flags = "iu") => new RegExp(source, flags);

  const FUEL_WORDS = [
    ["benzyna", /(?<!\p{L})(?:benzyn\p{L}*|petrol|gasoline|бензин\p{L}*)/iu],
    ["diesel", /(?<!\p{L})(?:diesel\p{L}*|dizel\p{L}*|olej nap[eę]dowy|дизель\p{L}*)/iu],
    ["hybryda", /(?<!\p{L})(?:hybryd\p{L}*|hybrid\p{L}*|plug-?in|phev|mhev|гибрид\p{L}*)/iu],
    ["elektryk", /(?<!\p{L})(?:elektryk\p{L}*|(?:auto|samoch[oó]d|pojazd|silnik|nap[eę]d)\s+elektryczn\p{L}*|electric|b?ev|электр(?:о|ическ\p{L}*))(?!\p{L})|(?:^|[,;|])\s*elektryczn[yae]\s*(?=$|[,;|])/iu],
    ["lpg", /(?<!\p{L})(?:lpg|gaz)(?!\p{L})/iu],
  ];
  // A bare "automatyczna" is a gearbox only next to "skrzynia" or alone between
  // commas: "klimatyzacja automatyczna" is equipment.
  const GEARBOX_WORDS = [
    ["automatyczna", /(?<!\p{L})(?:automat(?!\p{L})|automatic|автомат(?!\p{L})|акпп)|skrzyni\p{L}*(?:\s+bieg[oó]w)?\s+automat\p{L}*|automatyczn\p{L}*\s+skrzyni\p{L}*|(?:^|[,;|])\s*automatyczn(?:a|y)\s*(?=$|[,;|])/iu],
    ["manualna", /(?<!\p{L})(?:manual(?!\p{L})|механика)|skrzyni\p{L}*(?:\s+bieg[oó]w)?\s+(?:manualn|r[eę]czn)\p{L}*|(?:manualn|r[eę]czn)\p{L}*\s+skrzyni\p{L}*|(?:^|[,;|])\s*manualn(?:a|y)\s*(?=$|[,;|])/iu],
  ];
  const BODY = /(?<!\p{L})(sedan|kombi|coup[eé]|suv|kamper|camper|hatchback|liftback|minivan|van|cabrio|kabriolet|crossover|pickup|pick-up)(?!\p{L})/giu;
  const MODEL_STOP = re(
    "^(?:od|do|max\\.?|min\\.?|maks\\.?|rok|roku|rocznik|roczniki|z|ze|w|na|za|silnik\\p{L}*|skrzyni\\p{L}*|przebieg\\p{L}*|bud[zż]et\\p{L}*|cen[ay]|kolor|nap[eę]d|vin|km|tys\\.?|używan\\p{L}*|now[yae]|benzyn\\p{L}*|petrol|diesel|dizel|hybryd\\p{L}*|hybrid|plug-?in|elektry\\p{L}*|automat\\p{L}*|manual\\p{L}*|sedan|kombi|suv|kamper|camper|hatchback|liftback|minivan|van|crossover|бензин|дизель|гибрид|автомат|механика|до|от)$"
  );
  const MAKE_NAMES = new Map(
    "Audi|BMW|Mercedes|Mercedes-Benz|Volkswagen|VW|Toyota|Skoda|Ford|Opel|Kia|Hyundai|Volvo|Renault|Peugeot|Citroen|Fiat|Mazda|Nissan|Honda|Lexus|Porsche|Tesla|SEAT|Cupra|Dacia|Jeep|Land|Mini|Suzuki|Subaru|Mitsubishi|Alfa|Jaguar|Chevrolet|Chrysler|Dodge|Infiniti|Genesis|DS|Smart|Saab|Lancia"
      .split("|")
      .map((name) => [name.toLowerCase(), name])
  );

  function clean(value) {
    return String(value || "")
      .replace(/\s+/g, " ")
      .replace(/^[\s:=,;|/•*.–—-]+/, "")
      .replace(/[\s:=,;|/–—-]+$/, "")
      .trim();
  }

  // 150000 → "150 000", 1250.5 → "1 250,50".
  function grouped(number) {
    const [whole, cents] = number.toFixed(2).split(".");
    return whole.replace(/\B(?=(\d{3})+(?!\d))/g, " ") + (cents === "00" ? "" : `,${cents}`);
  }

  function toNumber(raw, thousands) {
    const text = raw.trim();
    const number = /^\d{1,3}(?:[ .]\d{3})+(?:,\d+)?$/.test(text) ? Number(text.replace(/[ .]/g, "").replace(",", ".")) : Number(text.replace(",", "."));
    return thousands && number < 1000 ? Math.round(number * 1000) : number;
  }

  const KM = "(?:km|км|kilometr\\p{L}*|przebiegu)(?![\\p{L}/])";
  const UNIT = `(?:\\s*(${KM}|${CURRENCY}(?!\\p{L})))?`;
  const AMOUNT = re(`(${NUMBER})(${THOUSAND})?${UNIT}`, "iu");
  const SECOND = re(`^\\s*(?:-|–|—|do|до)\\s*(\\d{1,3}(?:[ .]\\d{3})+(?:,\\d{1,2})?|\\d+(?:[.,]\\d+)?)(?!\\d)(${THOUSAND})?${UNIT}`, "iu");
  const isKm = (unit) => re(`^${KM}`).test(unit || "");

  // The first amount of the text; of a range — "od 50 000 do 100 000 km",
  // "100-150 tys. zł" — the upper number. `of`: "km" or "money", so that
  // "2 000 zł - 150 000 km" is not a range.
  function amountIn(value, of) {
    const first = value.match(AMOUNT);
    if (!first) return null;
    const [raw, digits, thousands, unit] = first;
    const own = { number: toNumber(digits, thousands), thousands: Boolean(thousands), unit: unit || "", index: first.index };
    const second = value.slice(first.index + raw.length).match(SECOND);
    if (!second) return own;
    const [, upper, upperThousands, upperUnit] = second;
    const fits = of === "km" ? !upperUnit || isKm(upperUnit) : !isKm(upperUnit);
    if (!fits || (unit && !upperUnit)) return own;
    const number = toNumber(upper, upperThousands);
    if (number <= toNumber(digits, thousands || upperThousands)) return own;
    return { number, thousands: Boolean(upperThousands), unit: upperUnit || "", index: first.index };
  }

  // The same for a number that must carry its unit, anywhere in free text.
  function amountWithUnit(text, of) {
    for (const match of text.matchAll(re(`${NUMBER}`, "giu"))) {
      const found = amountIn(text.slice(match.index), of);
      if (found?.unit && isKm(found.unit) === (of === "km")) return found;
    }
    return null;
  }

  function mileageOf(value, { wanted = false, labelled = false } = {}) {
    const text = String(value || "");
    if (labelled) {
      const found = amountIn(text, "km");
      if (!found) return clean(text.split(/[,;|]/)[0]);
      // "przebieg do 150" in an order means 150 000 km.
      const number = wanted && !found.thousands && found.number < 1000 && !found.unit ? found.number * 1000 : found.number;
      return grouped(Math.round(number));
    }
    const found = amountWithUnit(text, "km");
    if (found) {
      // "Golf 8 120 000 km": eight is the model.
      return grouped(Math.round(found.number > 1_500_000 ? Number(String(found.number).slice(-6)) : found.number));
    }
    const short = text.match(re(`(?<!\\p{L})(?:do|max\\.?|maks\\.?)\\s+(${NUMBER})(${THOUSAND})(?!\\s*${CURRENCY})`));
    return short ? grouped(toNumber(short[1], short[2])) : "";
  }

  function currencyOf(value) {
    const token = String(value || "").match(re(`(?<!\\p{L})${CURRENCY}(?!\\p{L})|€`))?.[0]?.toLowerCase() || "";
    return !token ? "" : /^(?:eur|euro|€)$/.test(token) ? "EUR" : "PLN";
  }

  const NO_MONEY = { amount: "", currency: "" };

  function moneyOf(value) {
    const text = String(value || "");
    const share = text.match(/^\D{0,12}(\d{1,3}(?:[.,]\d+)?)\s*%/);
    if (share) return { amount: `${share[1]}%`, currency: "" };
    const found = amountIn(text, "money");
    if (!found || isKm(found.unit)) return NO_MONEY;
    const before = found.unit ? "" : text.slice(0, found.index);
    return { amount: grouped(found.number), currency: currencyOf(found.unit || before) };
  }

  // Money without a label: a number with its currency.
  function moneyIn(text) {
    const found = amountWithUnit(text, "money");
    if (found) return { amount: grouped(found.number), currency: currencyOf(found.unit) };
    const match = text.match(re(`(?:€|(?<!\\p{L})(?:eur|pln))\\s*(${NUMBER.replace("(?<![\\d.,\\p{L}])", "")})(${THOUSAND})?`));
    return match ? { amount: grouped(toNumber(match[1], match[2])), currency: currencyOf(match[0]) } : NO_MONEY;
  }

  function yearsOf(value) {
    const text = String(value || "");
    const range = text.match(/(?<![\d.,/-])((?:19[5-9]|20[0-4])\d)\s*(?:r\.?|rok\p{L}*)?\s*(?:-|–|—|do|до|\/)\s*((?:19[5-9]|20[0-4])\d)(?!\d)/iu);
    if (range) return range[1] === range[2] ? range[1] : `${range[1]}-${range[2]}`;
    const single = text.match(re(`(?:(?<!\\p{L})(od|do|min\\.?|max\\.?|maks\\.?|от|до|po|nie starsz\\p{L}* ni[zż]|nie nowsz\\p{L}* ni[zż])\\s+)?(?:rok\\p{L}*\\s+)?(${YEAR})\\s*(\\+|(?:r\\.?|roku)?\\s*(?:i|lub)\\s+(?:now|młod|mlod)\\p{L}*|w\\s*g[oó]r[eę])?`));
    // "05.2019", "05/2019": the year of a month, but not of a full date.
    if (!single) return text.match(/(?<![\d./-])\d{1,2}[./-]((?:19[5-9]|20[0-4])\d)(?!\d)/)?.[1] || "";
    const [, before = "", year, after = ""] = single;
    if (after || /^(?:od|min|от|po|nie starsz)/i.test(before)) return `od ${year}`;
    return /^(?:do|max|maks|до|nie nowsz)/i.test(before) ? `do ${year}` : year;
  }

  const MONTHS = ["stycz", "lut", "mar", "kwie", "maj", "czerw", "lip", "sierp", "wrze", "pazdz", "listop", "grud"];

  // The first full date as "2019-05-12", or "".
  function dateOf(value) {
    const text = String(value || "");
    let [year, month, day] = [];
    const iso = text.match(/(?<!\d)(\d{4})[-./](\d{1,2})[-./](\d{1,2})(?!\d)/);
    const usual = text.match(/(?<!\d)(\d{1,2})\s?[-./]\s?(\d{1,2})\s?[-./]\s?(\d{4}|\d{2})(?!\d)/);
    const words = fold(text).match(/(?<!\d)(\d{1,2})\s+(\p{L}{3,})\s+(\d{4})/u);
    if (iso) [, year, month, day] = iso;
    else if (usual) [, day, month, year] = usual;
    else if (words) {
      [, day, month, year] = words;
      month = MONTHS.findIndex((name) => month.startsWith(name)) + 1;
    }
    if (!year || !Number(month)) return "";
    if (String(year).length === 2) year = `20${year}`;
    const date = new Date(Date.UTC(Number(year), Number(month) - 1, Number(day)));
    if (date.getUTCMonth() + 1 !== Number(month) || date.getUTCDate() !== Number(day)) return "";
    return date.toISOString().slice(0, 10);
  }

  function vinIn(text, labelled) {
    const plain = text.match(/(?<![\p{L}\d])(?=[A-Z\d]*\d)(?=[A-Z\d]*[A-Z])[A-HJ-NPR-Z\d]{17}(?![\p{L}\d])/iu)?.[0];
    if (plain || !labelled) return (plain || "").toUpperCase();
    // "VIN: WBA FR7C 50B C123456"
    const joined = text.replace(/[\s-]/g, "").match(/^[A-HJ-NPR-Z\d]{17}/i)?.[0] || "";
    return joined.toUpperCase();
  }

  // "Audi Q5 WAU ZZZ FY5 K2 012345" → one word of 17 characters.
  function joinVin(line) {
    const tokens = line.split(" ");
    for (let from = 0; from < tokens.length; from += 1) {
      if (!/^[A-HJ-NPR-Z\d]{3}$/.test(tokens[from]) || !/[A-Z]/.test(tokens[from])) continue;
      let joined = "";
      for (let to = from; to < tokens.length && joined.length < 17; to += 1) {
        const token = tokens[to].replace(/[,;|]$/, "");
        if (!/^[A-HJ-NPR-Z\d]+$/.test(token)) break;
        joined += token;
        if (joined.length === 17 && /[A-Z].*\d{4}$/.test(joined) && to > from) {
          return [...tokens.slice(0, from), joined + tokens[to].slice(token.length), ...tokens.slice(to + 1)].join(" ");
        }
      }
    }
    return line;
  }

  // Without a label: 17 characters in one word, or a line of its own.
  function vinFree(segments) {
    const whole = vinIn(segments.map((segment) => segment.value).join(" | "), false);
    if (whole) return whole;
    const line = segments.find((segment) => segment.key === "free" && /^[A-HJ-NPR-Z\d]{13}\d{4}$/.test(segment.value.replace(/[\s-]/g, "")) && /[A-Z]/.test(segment.value));
    return line ? line.value.replace(/[\s-]/g, "") : "";
  }

  const isMake = (word) => CAR_MAKES.has(fold(String(word || "").replace(/^[("„]+|[,;:|)"”]+$/g, "")));

  // "bmw x5" → "BMW X5"; a model typed with capitals is left as it is.
  function modelCase(words) {
    const lower = words.join(" ") === words.join(" ").toLowerCase();
    return words.map((word, index) => {
      if (index === 0) return MAKE_NAMES.get(fold(word)) || (lower ? word.charAt(0).toUpperCase() + word.slice(1) : word);
      if (!lower || /^\d/.test(word) || /^(?:lub|albo|i)$/.test(word)) return word;
      return /\d/.test(word) || word.length < 3 ? word.toUpperCase() : word.charAt(0).toUpperCase() + word.slice(1);
    });
  }

  // The make and the model from the text that starts with them. After a label
  // "Toyota RAV4 Hybrid" keeps its last word: it is a part of the name.
  function takeModel(value, labelled = false) {
    const words = [];
    const tokens = clean(value).split(" ");
    for (let index = 0; index < tokens.length && words.length < 10; index += 1) {
      const token = tokens[index];
      const bare = token.replace(/^[("„]+|[,;|)"”]+$/g, "");
      if (!bare || /^[–—|(-]/.test(token)) break;
      if (MODEL_STOP.test(bare) && !(labelled && /^(?:Hybrid|Kombi|Van|Plug-?[Ii]n|Crossover)$/.test(bare))) break;
      // A year ends the model — except the Peugeot 2008.
      const afterMake = words.length === 1 && isMake(words[0]);
      if (/^(?:19[5-9]|20[0-4])\d(?!\d)/.test(bare) && !(bare === "2008" && fold(words[0] || "") === "peugeot")) break;
      // "X5 150 000 km": the mileage, not the model — but "Fiat 500, 110 000 km".
      const next = /[,;|)]$/.test(token) ? "" : tokens[index + 1] || "";
      // "Tesla Model 3 110 000 km": two groups of the number follow, three is the model.
      if (/^\d{1,3}$/.test(bare) && /^\d{3}(?![\d.])/.test(next) && !/^\d{3}(?!\d)/.test(tokens[index + 2] || "")) break;
      if (/^\d{1,3}(?:\.\d{3})+/.test(bare) || vinIn(bare, false)) break;
      if (/^\d{4,}/.test(bare) && !(afterMake && /^\d{4}$/.test(bare))) break;
      if (/^\d+$/.test(bare) && /^(?:tys|km|zł|zl|pln|eur)/i.test(next)) break;
      words.push(bare);
      if (/[,;|)]$/.test(token)) break;
    }
    while (words.length && /^(?:lub|albo|i|\/)$/i.test(words.at(-1))) words.pop();
    return clean(modelCase(words).join(" "));
  }

  /* --- lines --- */

  function looseLabel(key, rest, atStart, previous) {
    if (!/^\s/.test(rest)) return false;
    const next = rest.trim();
    const amount = /^(?:do|od|max\.?|maks\.?|min\.?|ok\.?|około|to|całkowity|calkowity|klienta|wynosi|km|до|от)?\s*(?:do\s+)?(?:€\s*)?\d/iu;
    switch (key) {
      case "make": return isMake(next.split(" ")[0]);
      // "Tesla Model 3" is a name, "marka BMW model X3" is two labels.
      case "model": return previous === "make" && /^\p{Lu}|^\d/u.test(next);
      case "makeModel": return isMake(next.split(" ")[0]);
      case "marker": return isMake(next.split(" ")[0]);
      case "year": return re(`^(?:prod\\.?|produkcji|od|do|min\\.?|max\\.?)?\\s*(?:19|20)\\d{2}`).test(next);
      case "firstRegistration": case "inspection": return /^(?:od|do|w|dnia|z)?\s*\d/i.test(next);
      case "mileage": case "budget": case "deposit": case "price": case "discount": return amount.test(next);
      case "body": return new RegExp(`^${BODY.source}`, "iu").test(next);
      case "fuel": return FUEL_WORDS.some(([, word]) => next.search(word) === 0) || /^(?:elektryczn|spalinow|on(?!\p{L}))/iu.test(next);
      case "gearbox": return /^(?:automat|manual|r[eę]czn|автомат|механ)/iu.test(next);
      case "vin": return /^[A-HJ-NPR-Z\d]{3}/i.test(next);
      case "expected": case "required": return atStart;
      default: return /^(?:\+?\d|\p{Lu})/u.test(next);
    }
  }

  // [{ key, value, line }]; free text has the key "free".
  function segmentsOf(text) {
    const segments = [];
    const lines = String(text || "").normalize("NFC").replace(/[\u00a0\u2007\u202f]/g, " ").replace(/(?<=\S) *\t+ *(?=\S)/g, " | ").replace(/\t/g, " ").split(/\r?\n/);
    let open = null; // a label waiting for its value on the next line
    lines.forEach((raw, line) => {
      const bullet = /^\s*(?:[-–—•*·▪✓]|\d{1,2}[.)])\s+/.test(raw);
      const source = joinVin(raw.replace(/^\s*(?:[-–—•*·▪✓]|\d{1,2}[.)])\s+/, "").replace(/\s+/g, " ").trim());
      if (!source) return;
      const folded = foldSame(source);
      const cuts = [];
      let current = open?.key || "free";
      for (const match of folded.matchAll(LABEL)) {
        if (cuts.length && match.index < cuts.at(-1).from) continue;
        const key = LABEL_KEY.get(match[1]);
        const rest = source.slice(match.index + match[1].length);
        const separator = rest.match(SEPARATOR)?.[0];
        const alone = !clean(rest) && !cuts.length && match.index === 0;
        const strict = separator !== undefined || alone;
        // Inside a list of equipment only a label with ":" or a number ends it.
        const inList = current === "required" || current === "expected";
        // "automatyczna skrzynia biegów" is a value, not a label.
        if (key === "gearbox" && /(?:automat|manual|recz)\p{L}*\s+$/iu.test(folded.slice(0, match.index))) continue;
        if (!strict && inList && !/^\s+(?:do\s+|max\s+)?\d/.test(rest)) continue;
        if (!strict && !looseLabel(key, rest, match.index === 0, current)) continue;
        cuts.push({ key, start: match.index, from: match.index + match[1].length + (separator?.length || 0) });
        current = key;
      }
      const head = clean(source.slice(0, cuts[0]?.start ?? source.length));
      if (head) {
        const listGoesOn = segments.at(-1) && ["required", "expected"].includes(segments.at(-1).key) && (bullet || !segments.at(-1).value) && segments.at(-1).line === line - 1;
        if (listGoesOn) {
          segments.at(-1).value = clean([segments.at(-1).value, head].filter(Boolean).join(", "));
          segments.at(-1).line = line;
        } else if (open && !open.value) {
          open.value = head;
        } else {
          segments.push({ key: "free", value: head, line });
        }
      }
      open = null;
      cuts.forEach((cut, index) => {
        const segment = { key: cut.key, value: clean(source.slice(cut.from, cuts[index + 1]?.start ?? source.length)), line };
        segments.push(segment);
        open = segment.value ? null : segment;
      });
    });
    return segments;
  }

  // fold() that keeps every character in its place.
  function foldSame(value) {
    return [...value].map((char) => (char.length === 1 ? fold(char).toLowerCase().slice(0, 1) || char : char)).join("");
  }

  const YEARS_ONLY = re("^(?:od|do|min\\.?|max\\.?|z)?\\s*(?:rok\\p{L}*\\s*)?(?:19|20)\\d{2}\\s*(?:r\\.?|rok\\p{L}*)?\\s*(?:\\+|(?:-|–|do)\\s*(?:19|20)\\d{2}\\s*(?:r\\.?|rok\\p{L}*)?|i\\s+now\\p{L}*)?$");
  const OURS = new Set(LABELS.map(([key]) => key).filter((key) => key !== "skip"));

  function speaksOfCar(value) {
    if (/@/.test(value) || COMPANY_SIGNAL.test(value)) return false;
    return (
      value.split(/[,;|]\s*|\s+-\s+/).some((piece) => isMake(piece.trim().split(" ")[0]) || YEARS_ONLY.test(piece.trim())) ||
      FUEL_WORDS.some(([, word]) => word.test(value)) ||
      GEARBOX_WORDS.some(([, word]) => word.test(value)) ||
      new RegExp(BODY.source, "iu").test(value) ||
      Boolean(mileageOf(value))
    );
  }

  // "VIN: WBA…, 45 200 km", "zaliczka 5 000 zł, do 150 000 zł": the value and,
  // as free text, what stands behind it.
  function splitValue(segment) {
    let end = -1;
    if (segment.key === "deposit" || segment.key === "discount") {
      const amount = segment.value.match(re(`^.*?\\d.*?(?:%|(?<!\\p{L})${CURRENCY}(?!\\p{L})(?:\\s*(?:brutto|netto))?|(?=[;|]|,(?!\\d)|\\s[-–—]\\s))`));
      end = amount ? amount[0].length : -1;
    } else if (segment.key === "vin" || segment.key === "inspection") {
      end = segment.value.search(/[,;|]/);
    }
    if (end < 0) return [segment];
    const rest = clean(segment.value.slice(end));
    return [{ ...segment, value: clean(segment.value.slice(0, end)) }, ...(rest ? [{ key: "free", value: rest, line: segment.line }] : [])];
  }

  function read(text) {
    const segments = segmentsOf(text).flatMap(splitValue);
    const lineHasOurs = new Set(segments.filter((segment) => OURS.has(segment.key)).map((segment) => segment.line));
    const first = (...keys) => keys.map((key) => segments.find((segment) => segment.key === key && segment.value)?.value).find(Boolean) || "";
    // Without a label: free text about a car, and what follows a labelled value
    // in its segment ("Rok: 2019-2022 diesel").
    const free = segments
      .filter((segment) => (segment.key === "free" ? speaksOfCar(segment.value) || lineHasOurs.has(segment.line) : OURS.has(segment.key) && !["required", "expected", "vin", "inspection"].includes(segment.key)))
      .map((segment) => segment.value);
    // Money without a label is the budget or the price — never the advance or the discount.
    const money = segments.filter((segment) => !["skip", "deposit", "discount", "vin", "required", "expected"].includes(segment.key)).map((segment) => segment.value).join(" | ");
    // "kombi - diesel - 2020": a dash between words is a comma, between numbers a range.
    const freeText = free.join(" | ").replace(/(\D)\s[-–—]\s|\s[-–—]\s(?=\D)/g, "$1 | ");
    return { segments, first, free, freeText, money };
  }

  function modelFrom({ segments, first, free }) {
    const labelled = first("makeModel");
    if (labelled) return takeModel(labelled, true);
    const make = clean(first("make").split(/[,;|]/)[0]);
    const model = clean(first("model").split(/[,;|]/)[0]);
    if (make || model) return takeModel(`${make} ${model}`, true);
    const marked = segments.filter((segment) => segment.key === "marker" && segment.value);
    // The make may stand after other words: "Szukam: używana Toyota Corolla".
    for (const value of [...marked.map((segment) => segment.value), ...free]) {
      if (COMPANY_SIGNAL.test(value)) continue;
      const words = value.split(" ");
      const at = words.findIndex(isMake);
      if (at >= 0) return takeModel(words.slice(at).join(" "));
    }
    return marked.length ? takeModel(marked.at(-1).value) : "";
  }

  function fuelsFrom({ first, freeText }) {
    const labelled = first("fuel");
    const pick = (value) => FUEL_WORDS.filter(([, word]) => word.test(value)).map(([name]) => name);
    const own = pick(labelled);
    if (labelled && !own.length && /^on(?!\p{L})/iu.test(labelled)) own.push("diesel");
    if (labelled && !own.length && /^elektryczn/iu.test(labelled)) own.push("elektryk");
    return own.length ? own : pick(freeText);
  }

  function gearboxesFrom({ first, freeText }) {
    const labelled = first("gearbox");
    const own = [
      ...(/automat|автомат|акпп|dsg|tronic/iu.test(labelled) ? ["automatyczna"] : []),
      ...(/manual|r[eę]czn|механ|мкпп/iu.test(labelled) ? ["manualna"] : []),
    ];
    return own.length ? own : GEARBOX_WORDS.filter(([, word]) => word.test(freeText)).map(([name]) => name);
  }

  function bodyFrom({ first, freeText }) {
    const labelled = first("body");
    const words = [...(labelled || freeText).replace(/gran\s+coup[eé]/giu, " ").matchAll(BODY)].map((match) => match[1].toLowerCase().replace("coupé", "coupe").replace("kamper", "camper"));
    const types = ["sedan", "kombi", "coupe"].filter((type) => words.includes(type));
    const others = [...new Set(words.filter((word) => !types.includes(word)))].map((word) => (word === "suv" ? "SUV" : word));
    const other = clean(others.join(", ") || (!types.length ? labelled.replace(/^inne\s*:?\s*/i, "") : ""));
    return { type: types[0] || (other ? "inne" : ""), types: other ? [...types, "inne"] : types, other };
  }

  const yearLabelled = ({ first }) => first("year", "firstRegistration");
  function yearsFrom(parts) {
    const labelled = yearLabelled(parts);
    const value = yearsOf(labelled) || (dateOf(labelled) || "").slice(0, 4);
    if (value) return value;
    const model = modelFrom(parts);
    return yearsOf(model ? parts.freeText.replace(re(`${escape(model)}`), " ") : parts.freeText);
  }

  /* --- contracts --- */

  // Contracts 01 and 03: the car the client orders, the budget, the advance.
  function recognizeOrder(text) {
    const parts = read(text);
    const { first, freeText } = parts;
    const labelledMileage = first("mileage");
    const budget = moneyOf(first("budget") || first("price"));
    const total = budget.amount ? budget : moneyIn(parts.money);
    const advance = moneyOf(first("deposit"));
    return {
      vehicle: {
        make_model: modelFrom(parts),
        fuel: fuelsFrom(parts).filter((fuel) => fuel !== "lpg"),
        gearbox: gearboxesFrom(parts),
        first_registration: yearsFrom(parts),
        mileage_to: labelledMileage ? mileageOf(labelledMileage, { labelled: true, wanted: true }) : mileageOf(freeText),
        body: bodyFrom(parts),
        required_equipment: first("required"),
        expected_equipment: first("expected"),
      },
      budget: {
        total: total.amount,
        total_currency: total.currency || advance.currency || "PLN",
        advance: advance.amount,
        // One currency for the contract unless the text names another.
        advance_currency: advance.currency || total.currency || "PLN",
      },
    };
  }

  // Contract 02: the car that is sold.
  function recognizeSale(text) {
    const parts = read(text);
    const { first, freeText } = parts;
    const labelledMileage = first("mileage");
    const priced = moneyOf(first("price") || first("budget"));
    const price = priced.amount ? priced : moneyIn(parts.money);
    const discountText = first("discount");
    const discount = moneyOf(discountText);
    const fuels = fuelsFrom(parts);
    const labelledVin = first("vin");
    return {
      makeModel: modelFrom(parts),
      vin: (labelledVin && vinIn(labelledVin, true)) || vinFree(parts.segments),
      mileage: labelledMileage ? mileageOf(labelledMileage, { labelled: true }) : mileageOf(freeText),
      price: price.amount,
      currency: price.currency || "PLN",
      discount: discount.amount,
      discountCurrency: discount.currency || price.currency || "PLN",
      discountText,
      firstRegistration: dateOf(first("firstRegistration", "year")),
      inspection: dateOf(first("inspection")),
      fuel: fuels.includes("lpg") ? "LPG" : fuels.includes("hybryda") ? "H" : fuels.includes("elektryk") ? "EL" : fuels.includes("diesel") ? "ON" : fuels.includes("benzyna") ? "B" : "",
    };
  }

  return { recognizeOrder, recognizeSale, mileageOf, moneyOf, yearsOf, dateOf, grouped };
});
