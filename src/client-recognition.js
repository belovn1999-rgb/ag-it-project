/* Client data recognised from pasted text — one rule set for every contract
   (01/03 pdf.html, 02 umowa-sprzedazy.html). The owner's rules
   (docs/PROJECT-UMOWY.md §6), whatever order or labels the text comes in:

   - PESEL: 11 digits.  NIP: 10 digits.
   - Phone: Polish numbers as 9 digits, without +48 / 0048.
   - Address: "ul. Kolejowa 102, 05-092 Łomianki" — street with number, comma,
     postal code and city. The line with the postal code and city anchors it:
     everything else on that line belongs to the address, the street may also
     be on the line above or below.
   - Name: exactly two words, "Imię Nazwisko", even when the text gives the
     surname first, in capitals, with a middle name or with separate labels.
   - Document: 2–3 letters and digits ("ABC123456", "ABC 123 456", "MP1234567"),
     with or without a label; written back without spaces, in capitals.

   How it reads (since 2026-12-23): a line is cut at its labels; e-mail,
   document and numbers are taken out of the text first; what is left is cut
   into pieces at commas, semicolons, "|", tabs, " - ", " / ", the postal code
   and "ul." — and only then the name and the address are looked for.

   Loads in the browser (window.AutogoodClientRecognition) and in Node (tests). */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.AutogoodClientRecognition = factory();
})(typeof self !== "undefined" ? self : this, function () {
  function fold(value) {
    return String(value || "")
      .replace(/ł/g, "l")
      .replace(/Ł/g, "L")
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .toLowerCase();
  }

  // First names: Polish, plus the Belarusian / Ukrainian / Russian ones in the
  // spellings their passports use (export clients). Used only to tell the
  // first name from the surname.
  const FIRST_NAMES = new Set(
    `adam adrian albert alan aleksander alfred ambrozy andrzej antoni arkadiusz arnold artur bartlomiej bartosz benedykt bernard blazej bogdan boguslaw boleslaw borys bronislaw cezary czeslaw damian daniel dariusz dawid dominik edward edmund emil eryk eugeniusz fabian feliks filip franciszek fryderyk gabriel gerard grzegorz gustaw henryk hieronim hubert ignacy igor ireneusz jacek jakub jan janusz jaroslaw jerzy jozef julian juliusz kacper kajetan kamil karol kazimierz konrad konstanty kornel krystian krzysztof ksawery leon leonard leszek lucjan ludwik lukasz maciej maksymilian marcel marcin marek marian mariusz mateusz maurycy michal mieczyslaw mikolaj milosz miroslaw natan nikodem norbert olaf oliwer oskar patryk pawel piotr przemyslaw radoslaw rafal remigiusz robert roman ryszard sebastian seweryn slawomir stanislaw stefan szczepan szymon tadeusz teodor tobiasz tomasz tymon tymoteusz wactaw waclaw waldemar wieslaw wiktor wincenty witold wladyslaw wlodzimierz wojciech zbigniew zdzislaw zenon zygmunt
     ada adela adrianna agata agnieszka aleksandra alicja alina amelia anastazja aneta angelika anna antonina barbara beata bogumila bozena celina danuta daria dominika dorota edyta elwira elzbieta emilia ewa ewelina felicja gabriela genowefa grazyna halina hanna helena ilona irena iwona izabela jadwiga jagoda janina joanna jolanta julia julianna justyna kamila karina karolina katarzyna kazimiera kinga klaudia kornelia krystyna laura lena lidia liliana lucyna magdalena maja malgorzata maria marianna mariola marta martyna marzena michalina milena miroslawa monika natalia nikola nina oliwia patrycja paulina regina renata roksana roza sabina sandra sara stanislawa stefania sylwia teresa urszula wanda weronika wiesława wieslawa wiktoria wioletta zofia zuzanna zaneta
     aliaksandr aliaksei aleksandr aleksiej aleksey alexander alexey alexei anatoli anatolii andrei andrej andriej andrii andriy anton arseni arsenii artem artiom artsiom bohdan danila danylo denis denys dmitri dmitrij dmitry dmytro dzmitry evgeni evgeny eugene fedor fiodar gennadi gleb hennadii hleb ihar ilia ilya ivan iwan jauhen jewgienij jurij kanstantsin kiryl kirill konstantin leanid leonid maksim maksym maxim matvei mikalai mikhail mikita mykhailo mykola nazar nikita nikolai nikolay oleg oleh oleksandr oleksii pavel pavlo petro raman rostyslav ruslan sergei sergey sergiu serhii serhiy siarhei siergiej stanislau stanislav taras timur uladzimir vadim vadym valentin valentyn valerii valery vasili vasyl viktar viktor vitali vitalii vitaliy vladimir vladislav vladyslav volodymyr wladimir yan yaroslav yauheni yevhen yuri yurii yury zakhar
     alena alesia alesya aliona alla anastasia anastasiia anastasiya darina darya diana ekaterina elena evgenia halina inna irina iryna kateryna katerina katsiaryna khrystyna kristina krystsina ksenia kseniia kseniya larisa larysa lilia liliia liudmila liudmyla lyudmila maryia mariia mariya marina maryna nadezhda nadiia nadzeya nastassia natallia natalya oksana olena olga olha palina polina sofia sofiia snezhana svetlana sviatlana svitlana tatiana tatsiana tatyana tetiana uliana valeria valeryia valentina veranika vera veronika viera viktoria viktoriia viktoryia volha yana yelena yevheniia yulia yuliia yuliya zhanna
     michael john david thomas peter paul mark andreas markus christian sarah lisa`
      .split(/\s+/)
      .filter(Boolean)
  );

  const SURNAME_ENDING = /(?:ski|ska|cki|cka|dzki|dzka|wicz|owicz|ewicz|czyk|czak|szyk|niak|ak|ek|uk|yk|ik|enko|ko|ow|ew|ov|ova|ev|eva|in|ina|ich|icz|owa|ewa|ówna|uch|ec|iec|ga)$/;

  const CAR_MAKES = new Set(
    "audi bmw mercedes mercedes-benz volkswagen vw toyota skoda ford opel kia hyundai volvo renault peugeot citroen fiat mazda nissan honda lexus porsche tesla seat cupra dacia jeep land rover mini suzuki subaru mitsubishi alfa romeo jaguar chevrolet chrysler dodge infiniti genesis ds smart saab lancia".split(" ")
  );

  const COMPANY_SIGNAL = /(?:\bsp\.?\s*z\s*o\.?\s*o\.?|\bspółka\b|\bspolka\b|\bs\.\s?a\.|\bsp\.\s?j\.|\bsp\.\s?k\.|\bs\.\s?c\.|\bp\.?\s?h\.?\s?u\.?\b|\bf\.?\s?h\.?\s?u\.?\b|\bpphu\b|\bfirma\b|\bjdg\b|\bgmbh\b|\bltd\b|\bllc\b|\bsrl\b)/i;

  /* Labels. A label counts when it is followed by ":", "=", "|" or " - " — or,
     for the ones whose value is self-evident (PESEL 85…, tel. +48…, e-mail
     x@y, paszport AB…), by a space and that value — or when it is alone on its
     line (a pasted table). Longest first, so "Adres e-mail" is an e-mail and
     "Nazwisko i imię" is not two labels. */
  const ADDRESS_BARE = ["zamieszkały", "zamieszkała", "zam.", "adres zam."];
  const PHONE_LABELS = ["numer telefonu", "nr telefonu", "nr. tel.", "nr tel.", "nr tel", "tel. kom.", "tel. kontaktowy", "telefon kontaktowy", "telefon komórkowy", "telefon", "tel./fax", "tel.", "tel", "kom.", "kom", "komórka", "phone", "телефон", "тел."];
  const DOCUMENT_BARE = ["rodzaj, numer i seria dokumentu tożsamości", "seria i numer dowodu osobistego", "seria i nr dowodu osobistego", "seria i numer dowodu", "seria i nr dowodu", "seria i numer dokumentu", "seria i nr dokumentu", "seria i numer paszportu", "seria i nr paszportu", "numer dowodu osobistego", "nr dowodu osobistego", "numer dowodu", "nr dowodu", "numer paszportu", "nr paszportu", "numer dokumentu", "nr dokumentu", "nr dok.", "dokument tożsamości", "dowód osobisty", "dowod osobisty", "dowodem osobistym", "dow. osobisty", "dow. osob.", "dow. os.", "dow.os.", "seria i numer", "seria i nr", "dowód", "dowod", "paszportem", "paszport", "karta pobytu", "kartą pobytu", "legitymujący się", "legitymująca się", "d.o."];
  const LABELS = [
    ["nameReversed", ["nazwisko i imię", "nazwisko i imie", "nazwisko, imię", "nazwisko, imie", "nazwisko/imię"]],
    ["name", ["imię i nazwisko / nazwa", "imię i nazwisko/nazwa", "imię i nazwisko", "imie i nazwisko", "klient", "zleceniodawca", "kupujący", "kupujacy", "nabywca", "nazwa firmy", "nazwa", "firma"]],
    ["firstName", ["imię", "imie", "imiona"], ["imię", "imie"]],
    ["lastName", ["nazwisko"], ["nazwisko"]],
    ["email", ["adres e-mail", "adres email", "e-mail", "email", "e-mail do akceptacji i korespondencji", "mail"], ["adres e-mail", "adres email", "e-mail", "email", "mail"]],
    ["address", ["adres zamieszkania / siedziby", "adres zamieszkania", "adres zameldowania", "adres do korespondencji", "adres siedziby", "miejsce zamieszkania", "siedziba", "adres", ...ADDRESS_BARE], ADDRESS_BARE],
    ["street", ["ulica i numer", "ulica", "ulica i nr"]],
    ["house", ["nr domu", "numer domu", "nr budynku", "numer budynku", "dom"]],
    ["flat", ["nr mieszkania", "numer mieszkania", "nr lokalu", "numer lokalu", "mieszkanie", "lokal"]],
    ["postal", ["kod pocztowy", "kod"], ["kod pocztowy"]],
    ["city", ["miejscowość", "miejscowosc", "miasto"]],
    ["pesel", ["pesel/nip", "pesel", "nr pesel", "numer pesel"], ["pesel", "nr pesel", "numer pesel"]],
    ["nip", ["nip", "nr nip", "numer nip"], ["nip", "nr nip", "numer nip"]],
    ["phone", PHONE_LABELS, PHONE_LABELS],
    ["document", [...DOCUMENT_BARE, "dokument", "do", "id"], DOCUMENT_BARE],
    ["other", ["auto", "pojazd", "samochód", "samochod", "marka i model", "marka", "model", "vin", "budżet do", "budżet", "budzet", "zaliczka", "cena do", "cena", "przebieg do", "przebieg", "rok do", "rok", "rocznik", "paliwo", "skrzynia", "nadwozie", "rabat", "kwota", "uwagi", "nr konta", "konto", "bank", "regon", "krs", "bdo", "wyposażenie", "dodatkowe", "nazwisko panieńskie", "nazwisko rodowe", "imię ojca", "imię matki", "imiona rodziców", "data urodzenia", "miejsce urodzenia", "obywatelstwo", "województwo", "powiat", "gmina", "kraj", "data wydania", "data ważności", "ważny do", "organ wydający", "wydany przez", "wydana przez"], ["regon", "krs", "bdo", "nr konta", "konto", "wydany przez", "wydana przez", "ważny do", "data wydania", "data urodzenia", "imię ojca", "imię matki"]],
  ];

  const labelIndex = [];
  for (const [kind, names, bare = []] of LABELS) {
    for (const name of names) labelIndex.push({ kind, name, bare: bare.includes(name) });
  }
  labelIndex.sort((a, b) => b.name.length - a.name.length);

  function escapeRegExp(value) {
    return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  const LABEL_PATTERN = new RegExp(
    `(?<![\\p{L}\\d])(${labelIndex.map((label) => escapeRegExp(label.name)).join("|")})(?![\\p{L}])`,
    "giu"
  );

  const REGISTER = new Set(["regon", "krs", "bdo", "nr konta", "konto"]);

  // The label at this match, or null; `end` is where its value starts.
  function labelAt(line, match) {
    const name = match[1].toLowerCase();
    const entry = labelIndex.find((label) => label.name === name);
    if (!entry) return null;
    const rest = line.slice(match.index + match[0].length);
    // "do:" is a document only as the shorthand "DO:" or before a document
    // number; "do: 150000" is a mileage or a price.
    if (name === "do" && match[1] !== "DO" && !/^\s*:\s*[A-Z]{2,3}[\s-]?\d{3}/i.test(rest)) return null;
    if (/^\s*[:=|]/.test(rest) || /^\s+-\s/.test(rest)) return entry;
    if (!rest.trim() && !line.slice(0, match.index).trim()) return entry;
    if (!entry.bare) return null;
    if (entry.kind === "email") return /^\s+\S+@/.test(rest) ? entry : null;
    if (entry.kind === "document") return /^\s*\.?\s*-?\s*[A-Z0-9]/i.test(rest) ? entry : null;
    // "REGON 123456789" is not a phone, "KRS 0000123456" is not a NIP.
    if (REGISTER.has(name)) return /^\s*\.?\s*\d/.test(rest) ? entry : null;
    if (entry.kind === "address" || entry.kind === "other") return /^\s+\S/.test(rest) ? entry : null;
    if (entry.kind === "firstName" || entry.kind === "lastName") {
      // "Imię Adam Nazwisko Kalinowski": only when the line names both.
      return /imi[eę]/i.test(line) && /nazwisk/i.test(line) && !/^\s+(?:i|oraz)\s/i.test(rest) && /^\s+\p{L}/u.test(rest) ? entry : null;
    }
    return /^\s*\.?\s*(?:(?:nr|numer)\.?)?\s*-?\s*[+(\d]/i.test(rest) || (entry.kind === "nip" && /^\s*PL\s?\d/i.test(rest)) ? entry : null;
  }

  function cleanValue(value) {
    return String(value || "")
      .replace(/^[\s:=,;|/–-]+/, "")
      .replace(/[\s,;|/–-]+$/, "")
      .trim();
  }

  // Bullets, list numbers, non-breaking spaces, tabs between table cells.
  function prepareLines(text) {
    return String(text || "")
      .replace(/[\u200b-\u200d\ufeff]/g, "")
      .replace(/[\u00a0\u2000-\u200a\u202f]/g, " ")
      .replace(/[‐‑‒–—−]/g, "-")
      .split(/\r?\n/)
      .map((line) =>
        line
          .replace(/^\s*(?:[•·▪●◦*✓✔➤>]+\s*|-\s*(?=[\p{L}+\d(])|\d{1,2}[.)]\s+(?=\p{L}))/u, "")
          .replace(/\t+/g, " | ")
          .replace(/\s+/g, " ")
          // "05 - 092" and "669 - 050 - 903" are one number each.
          .replace(/(?<!\d)(\d{2}) ?- ?(\d{3})(?!\d|-\d| \d{3} \d{3}(?!\d))/g, "$1-$2")
          .replace(/(?<!\d)(\d{3}) - (\d{3}) - (\d{3})(?!\d)/g, "$1-$2-$3")
          // "102 / 5" → "102/5", but not "Lipowa 3 / 691 000 111".
          .replace(/(?<![\d/-])(\d{1,4}[A-Za-z]?) ?\/ ?(\d{1,2}[A-Za-z]?|\d{3}(?![ .-]\d{3}))(?![\d/\p{L}-])/gu, "$1/$2")
          // "A B C 123456" → "ABC123456"
          .replace(/(?<![\p{L}\d])([A-Z]) ([A-Z]) ([A-Z]) ?(\d{3}) ?(\d{3})(?!\d)/gu, "$1$2$3$4$5")
          // "ul.Kolejowa" → "ul. Kolejowa"
          .replace(/(?<![\p{L}\d@.])(ul|al|pl|os)\.(?=\p{L})/giu, "$1. ")
          .trim()
      )
      .map(joinDocument)
      .filter(Boolean);
  }

  // "ABC 123 456" → "ABC123456": in one word it cannot be read as a part of the
  // phone or the PESEL that stands next to it.
  function joinDocument(line) {
    const found = documentIn(line);
    return found ? `${line.slice(0, found.index)}${found.number}${line.slice(found.index + found.raw.length)}` : line;
  }

  // Each line is cut at its labels: [{ kind, label, value, line }]. Text before
  // the first label on a line is a segment of kind "free".
  function segmentize(text) {
    const segments = [];
    prepareLines(text).forEach((line, lineIndex) => {
      const cuts = [];
      for (const match of line.matchAll(LABEL_PATTERN)) {
        const entry = labelAt(line, match);
        if (entry) cuts.push({ entry, start: match.index, end: match.index + match[0].length });
      }
      let cursor = 0;
      let kind = "free";
      let label = "";
      const push = (end) => {
        const value = cleanValue(line.slice(cursor, end));
        if (value || kind !== "free") segments.push({ kind, label, value, line: lineIndex });
      };
      for (const cut of cuts) {
        push(cut.start);
        kind = cut.entry.kind;
        label = cut.entry.name;
        cursor = cut.end;
      }
      push(line.length);
    });
    return segments.flatMap(splitTrailing);
  }

  // "PESEL 85010112345, Kolejowa 102, 05-092 Łomianki": a number or e-mail
  // label takes only its value; the rest of the line is free text again.
  function splitTrailing(segment) {
    let value = "";
    let rest = "";
    if (segment.kind === "email") {
      const head = segment.value.match(/^\S*@\S*?(?=[,;]|\s|$)/);
      if (!head) return [segment];
      value = head[0];
      rest = segment.value.slice(head[0].length);
    } else if (["pesel", "nip", "phone"].includes(segment.kind)) {
      const numbers = extractNumbers(segment.value);
      const fits = segment.label === "pesel/nip" ? ["pesel", "nip"] : [segment.kind];
      const own = numbers.found.find((number) => fits.includes(number.kind));
      if (!own) return [segment];
      value = own.value;
      rest = [numbers.rest, ...numbers.found.filter((number) => number !== own).map((number) => number.value)].join(" | ");
      if (own.kind !== segment.kind) segment = { ...segment, kind: own.kind };
    } else {
      return [segment];
    }
    rest = cleanValue(rest);
    return [{ ...segment, value: cleanValue(value) }, ...(rest ? [{ kind: "free", label: "", value: rest, line: segment.line }] : [])];
  }

  /* --- identity document ---------------------------------------------------- */

  // 2–3 letters and 6–7 digits. Words that stand before a number in any
  // paste ("DO 150 000", "TEL 669…", "PLN 120 000") are not a series.
  const NOT_A_SERIES = new Set("do od nr no tel kom fax pl km rok vin nip krs bdo eur pln usd zl max min ccm kw bmw vw kia ds na za ok ul al os pl m lok id kod woj ca il euro".split(" "));
  const DOCUMENT_NUMBER = /(?<![\p{L}\d/-])([A-Za-z]{2,3})(\s?-?\s?)(\d{3}[\s-]?\d{4}|\d{3}[\s-]?\d{3}|\d{2}[\s-]\d{2}[\s-]\d{2,3})(?![\p{L}\d])(?!\s*(?:km|zł|zl|pln|eur|euro|€|tys))/giu;

  function documentIn(value) {
    const text = String(value || "");
    for (const match of text.matchAll(DOCUMENT_NUMBER)) {
      const [raw, series, gap, digits] = match;
      if (NOT_A_SERIES.has(series.toLowerCase())) continue;
      // Lower case only when written together: "abc123456", not "auto 150 000".
      if (gap && series !== series.toUpperCase()) continue;
      // "MOB 600 100 205" is a phone: one more group of three, and no more.
      if (/\D/.test(digits) && /^[\s-]\d{3}(?!\d|[\s-]\d)/.test(text.slice(match.index + raw.length))) continue;
      return { raw, index: match.index, number: `${series}${digits}`.replace(/[\s-]/g, "").toUpperCase() };
    }
    return null;
  }

  function documentTypeOf(label, number) {
    const name = fold(label);
    if (/paszport/.test(name)) return "paszport";
    if (/kart[aą] pobytu/.test(name)) return "karta pobytu";
    if (/dow|d\.o\.|^do$/.test(name)) return "dowód osobisty";
    // Without a label: the Polish ID card is 3 letters and 6 digits, a
    // passport 2 letters and 7 digits.
    return /^[A-Z]{2}\d/.test(number) ? "paszport" : "dowód osobisty";
  }

  // The number of a labelled document may also be foreign: letters and digits
  // mixed ("L01X00T47") or digits only ("45 10 123456").
  function labelledDocument(value) {
    const text = String(value || "").replace(/(?<!\p{L})(?:seria|numer|nr|no)(?!\p{L})\.?\s*:?/giu, " ").replace(/\s+/g, " ").trim();
    const usual = documentIn(text);
    if (usual) return usual.number;
    const digits = text.match(/^\D{0,3}((?:\d[\s-]?){5,10})(?![\p{L}\d])/u);
    if (digits) return digits[1].replace(/[\s-]/g, "");
    const mixed = text.match(/(?<![\p{L}\d])(?=[A-Z\d]*\d)[A-Z\d]{6,14}(?![\p{L}\d])/iu);
    return mixed ? mixed[0].toUpperCase() : "";
  }

  // Finds the document and takes it out of the segments, so that its letters
  // and digits do not end up in the name, the phone or the address.
  function takeDocument(segments) {
    let found = null;
    const rest = [];
    segments.forEach((segment, index) => {
      if (segment.kind === "document") {
        const value = segment.value || "";
        // A label alone on its line: the value is on the next one.
        const next = segments[index + 1];
        const source = value || (next && next.kind === "free" && !/^\d{11}$|@/.test(next.value) && !POSTAL.test(next.value) ? next.value : "");
        const [head, ...tail] = source.split(/[,;|]/);
        const number = labelledDocument(head);
        if (number && (!found || !found.labelled)) {
          found = { type: documentTypeOf(`${segment.label} ${head}`, number), number, labelled: true };
        }
        // A bare "Dowód osobisty" before the real label keeps its type.
        if (!number && !found) found = { type: documentTypeOf(segment.label, ""), number: "", labelled: false };
        if (!value) {
          if (number) next.value = cleanValue(tail.join(","));
        } else {
          // "dowód osobisty ABC123456 Kolejowa 102": what follows is free text.
          const usual = documentIn(head.replace(/(?<!\p{L})(?:seria|numer|nr)(?!\p{L})\.?\s*:?\s*/giu, ""));
          const plain = head.replace(/(?<!\p{L})(?:seria|numer|nr)(?!\p{L})\.?\s*:?\s*/giu, "");
          const after = cleanValue([usual ? plain.slice(usual.index + usual.raw.length) : "", ...tail].join(" | "));
          if (after) rest.push({ kind: "free", label: "", value: after, line: segment.line });
        }
        return;
      }
      if (["free", "name", "address"].includes(segment.kind) && segment.value) {
        const usual = documentIn(segment.value);
        if (usual) {
          if (!found || !found.number) found = { type: found?.type || documentTypeOf("", usual.number), number: usual.number, labelled: false };
          rest.push({ ...segment, value: cleanValue(`${segment.value.slice(0, usual.index)} | ${segment.value.slice(usual.index + usual.raw.length)}`) });
          return;
        }
      }
      rest.push(segment);
    });
    return { document: found && found.number ? { type: found.type, number: found.number } : { type: "", number: "" }, segments: rest };
  }

  /* --- numbers -------------------------------------------------------------- */

  function peselChecksumValid(digits) {
    if (!/^\d{11}$/.test(digits)) return false;
    const weights = [1, 3, 7, 9, 1, 3, 7, 9, 1, 3];
    const sum = weights.reduce((total, weight, index) => total + weight * Number(digits[index]), 0);
    return (10 - (sum % 10)) % 10 === Number(digits[10]);
  }

  // The first six digits of a PESEL are a date: month 1–12 (+20, +40, +60, +80
  // for the century), day 1–31.
  function peselPlausible(digits) {
    const month = Number(digits.slice(2, 4)) % 20;
    const day = Number(digits.slice(4, 6));
    return peselChecksumValid(digits) && month >= 1 && month <= 12 && day >= 1 && day <= 31;
  }

  // A run of number-like tokens ("+48", "601-234-567", "22 456 78 90") split
  // into the numbers it holds: PESEL 11, NIP 10, phone 9 (or +48 + 9).
  function classifyGroup(raw) {
    // "+48", "0048", "(+48)", "(0048)" all mark an international prefix.
    const plus = /^\s*\(?\s*(?:\+|00)/.test(raw);
    let digits = raw.replace(/\D/g, "");
    if (/^00/.test(digits) && plus) digits = digits.slice(2);
    if (plus) {
      if (digits.startsWith("48") && digits.length === 11) return { kind: "phone", value: digits.slice(2) };
      if (digits.length >= 10 && digits.length <= 13 && !digits.startsWith("48")) return { kind: "phone", value: `+${digits}` };
      return null;
    }
    if (digits.length === 9) return { kind: "phone", value: digits };
    // "Polna 8 601 234 567", "Polna 12 601 234 567": a house number in front of
    // a phone. Nobody writes a NIP or a PESEL in groups of 1–2, 3, 3 and 3.
    if (/^\s*\d{1,2} \d{3}[ .-]?\d{3}[ .-]?\d{3}\s*$/.test(raw)) return null;
    if (digits.length === 10) return { kind: "nip", value: digits };
    if (digits.length === 11) {
      // "48601234567" is a phone written without "+" unless it is a valid PESEL.
      if (digits.startsWith("48") && !peselPlausible(digits)) return { kind: "phone", value: digits.slice(2) };
      return { kind: "pesel", value: digits };
    }
    return null;
  }

  // { found: the numbers in the text, rest: the text without them }.
  function extractNumbers(value) {
    const tokens = String(value || "")
      // "Peugeot 2008 120 000 km", "5 000 zł", "2018-2019": not a part of any number of ours.
      .replace(/(?<![\d-])(?:19|20)\d{2}\s*[-–/]\s*(?:19|20)\d{2}(?![\d-])/g, " | ")
      .replace(/(?<![\d.,])(?:\d{1,3}[ .]\d{3}|\d+)(?:,\d{1,2})?\s*(?:tys\.?\s*)?(?:km|zł|zl|pln|eur|euro|€)(?!\p{L})/giu, " | ")
      .replace(/(?<![\p{L}\d])PL\s?(?=\d{3}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)|\d{10}(?!\d))/giu, "")
      .replace(/([,;|])(?=\S)/g, "$1 ")
      .split(/\s+/)
      .filter(Boolean);
    const found = [];
    const rest = [];
    let run = [];
    const flush = () => {
      let index = 0;
      while (index < run.length) {
        let taken = null;
        for (let end = run.length; end > index; end -= 1) {
          const group = classifyGroup(run.slice(index, end).join(" "));
          if (group) {
            taken = { group, end };
            break;
          }
        }
        if (taken) {
          found.push(taken.group);
          rest.push("|");
          index = taken.end;
        } else {
          rest.push(run[index]);
          index += 1;
        }
      }
      run = [];
    };
    for (const token of tokens) {
      const bare = token.replace(/[,;.|]+$/, "");
      const numeric = /^(?:\+|00)?\(?\+?\d[\d().-]*$/.test(bare) && !/^\d{2}-\d{3}$/.test(bare);
      if (numeric) {
        // "Lipowa 3 +48 691 000 111": the prefix starts a new number.
        if (/^\(?\+/.test(bare)) flush();
        run.push(bare);
        // A comma ends the number: "601 234 567, 90010112340".
        if (bare !== token) {
          flush();
          rest.push("|");
        }
      } else {
        flush();
        rest.push(token);
      }
    }
    flush();
    return { found, rest: rest.join(" ") };
  }

  function numbersIn(value) {
    return extractNumbers(value).found;
  }

  /* --- address -------------------------------------------------------------- */

  const STREET_PREFIX = /^(ul\.?|ulica|al\.?|aleja|aleje|pl\.?|plac|os\.?|osiedle|rondo|skwer|bulwar)(?=\s|$)\s*/i;
  const POSTAL = /(?<![\d/])(\d{2})\s?-\s?(\d{3})(?!\d|-\d)/;
  // "05 092" and "05092": only when nothing better is there and a street or a
  // place stands next to it (see findPostal).
  const LOOSE_POSTAL = /(?<![\d/.,-])(\d{2}) ?(\d{3})(?![\d/]|[ .,]\d)/;
  const BELARUS_POSTAL = /(?<![\d/.,-])(2[1-4]\d{4})(?!\d)/;
  const NOT_A_PLACE = new Set(
    "przy w na pan pani panna polska poland polsko rp białoruś bialorus belarus ukraina ukraine niemcy germany deutschland pln eur euro zł zl km kw ccm cm3 usd brutto netto diesel benzyna hybryda elektryk automat automatyczna manual manualna sedan kombi coupe suv hatchback lpg adres klient dane do umowy nr numer dowodu dowód dowod osobisty seria i paszport paszportu dokument dokumentu pesel nip tel telefon mail e-mail email ul ulica kod pocztowy miasto wydany wydana przez oraz tys rok dzień dobry witam pozdrawiam proszę dziękuję".split(" ")
  );
  const ROMAN = /^(?=[IVXLC]+$)M*(C[MD]|D?C{0,3})(X[CL]|L?X{0,3})(I[XV]|V?I{0,3})$/;

  function capitalizeWord(word) {
    if (ROMAN.test(word)) return word;
    if (word !== word.toLowerCase() && word !== word.toUpperCase()) return word;
    return word
      .toLowerCase()
      .split("-")
      .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
      .join("-");
  }

  function titlePlace(value) {
    const small = new Set(["i", "w", "z", "nad", "pod", "na", "przy", "im.", "św."]);
    return value
      .split(" ")
      .map((word, index) => (index && small.has(word.toLowerCase()) ? word.toLowerCase() : /^\p{L}/u.test(word) ? capitalizeWord(word) : word))
      .join(" ");
  }

  const FLAT = "(?:m\\.?|lok\\.?|lokal|mieszk\\.?|mieszkanie|nr mieszkania)";

  // Towns of two words, when no comma tells the town from the street.
  const TOWN_FIRST = new Set("stare stary stara nowe nowy nowa wielkie wielki wielka male maly mala dolne gorne zielona jelenia ruda biala biale czarna dabrowa zdunska swieta swiety kamienna kamien bielsko kedzierzyn konstancin czechowice golub ostrow".split(" "));
  const TOWN_SECOND = /^(?:mazowieck|podlask|wielkopolsk|wlkp|slask|trybunalsk|lodzk|kujawsk|lubelsk|krajensk|pomorsk|dolnoslask|opolsk|malopolsk|swietokrzysk|gdansk[ia]$|koscieln|zdroj)/;

  function normalizeStreet(raw, city) {
    const street = cleanValue(raw)
      .replace(/\s+/g, " ")
      .replace(/(\p{L}\.?)\s+(?:nr|numer)\.?\s*(?=\d)/giu, "$1 ")
      .replace(/(\d+[A-Za-z]?)\s*\/\s*(\d+[A-Za-z]?)/g, "$1/$2")
      .replace(new RegExp(`(\\d+[A-Za-z]?)\\s*[,|/]?\\s*${FLAT}\\s*(\\d+[A-Za-z]?)(?![\\p{L}\\d])`, "giu"), "$1/$2");
    const prefix = street.match(STREET_PREFIX);
    let rest = prefix ? street.slice(prefix[0].length) : street;
    rest = titlePlace(rest);
    if (prefix) {
      const word = prefix[1].replace(/\.$/, "").toLowerCase();
      const short = { ul: "ul.", ulica: "ul.", al: "al.", pl: "pl.", os: "os." }[word];
      return `${short || capitalizeWord(prefix[1])} ${rest}`.trim();
    }
    // A village address has the place name instead of a street: "Zielonki 12".
    const name = rest.replace(/\s*\d.*$/, "").trim();
    if (city && fold(name) === fold(city)) return rest;
    return `ul. ${rest}`;
  }

  const HOUSE = `\\d{1,4}[A-Za-z]?(?:\\s*[/-]\\s*\\d{1,4}[A-Za-z]?)?`;
  const NUMBER_ONLY = new RegExp(`^(?:nr\\.?\\s*)?${HOUSE}(?:\\s*,?\\s*${FLAT}\\s*\\d+[A-Za-z]?)?$`, "iu");
  const FLAT_ONLY = new RegExp(`^${FLAT}\\s*\\d+[A-Za-z]?$`, "iu");

  function looksLikeStreet(value) {
    if (!value || /@/.test(value) || POSTAL.test(value)) return false;
    if (CAR_MAKES.has(fold(value.split(/\s/)[0]))) return false;
    if (/\d\s*(?:km|kw|ccm|cm3|zł|zl|pln|eur|euro|€|tys)(?!\p{L})/iu.test(value)) return false;
    if (STREET_PREFIX.test(value)) return true;
    const digits = value.replace(/\D/g, "");
    return (
      /\p{L}{2,}/u.test(value) &&
      new RegExp(`\\p{L}[\\p{L}.'-]*\\.?\\s+(?:(?:nr|numer)\\.?\\s*)?\\d{1,4}[A-Za-z]?(?:\\s*[/-]\\s*\\d{1,4}[A-Za-z]?|\\s*${FLAT}\\s*\\d+)?(?![\\p{L}\\d])`, "iu").test(value) &&
      digits.length <= 8
    );
  }

  function stripRegion(value) {
    return cleanValue(
      cleanValue(value)
        .replace(/(?:^|\s)\(?(?:woj\.?|województwo|pow\.?|powiat|gm\.?|gmina)\s.*$/iu, "")
        .replace(/(?:^|\s)\(?(?:Polska|Poland|RP|PL)\)?\.?$/iu, "")
        .replace(/^(?:poczta|m\.st\.)\s+/iu, "")
    ).replace(/\.$/, "");
  }

  // A town: one to four words, no digits, not a person, a car or a unit.
  function isPlace(value, { used = [], direct = false } = {}) {
    const words = value.split(/\s+/).filter(Boolean);
    if (!words.length || words.length > 4 || STREET_PREFIX.test(value)) return false;
    if (!words.every((word) => /^\p{L}[\p{L}'.-]*$/u.test(word)) || value.replace(/[^\p{L}]/gu, "").length < 2) return false;
    if (words.some((word) => NOT_A_PLACE.has(word.toLowerCase())) || CAR_MAKES.has(fold(words[0]))) return false;
    if (!direct && !/^\p{Lu}/u.test(words[0])) return false;
    const flat = words.map(fold);
    if (used.some((word) => flat.includes(word))) return false;
    return !words.some(isFirstName);
  }

  // "Pan", "Pani", titles: not part of the name.
  const HONORIFIC = /^(?:pan|pani|panna|państwo|panstwo|p\.|sz\.?p\.?|mr\.?|mrs\.?|ms\.?|dr\.?|mgr\.?|inż\.?|inz\.?|prof\.?)$/i;

  // "Adam Kalinowski Kolejowa 102" → ["Adam Kalinowski", "Kolejowa 102"]:
  // a known first name among the first two words and a street after the name.
  function splitLeadingName(value) {
    const all = value.split(" ");
    const words = all.slice(Math.max(0, all.findIndex((word) => !HONORIFIC.test(word))));
    const plain = (word) => /^\p{L}[\p{L}'-]+$/u.test(word || "");
    const at = isFirstName(words[0]) ? 0 : isFirstName(words[1]) ? 1 : -1;
    if (at < 0 || !plain(words[0]) || !plain(words[1])) return [value];
    let end = at + 1;
    while (end < words.length && isFirstName(words[end])) end += 1;
    if (at === 0) end += 1;
    const rest = words.slice(end).join(" ");
    if (end >= words.length || !words.slice(0, end).every(plain) || !looksLikeStreet(rest)) return [value];
    return [words.slice(0, end).join(" "), rest];
  }

  // After a postal code: "Łomianki Adam Kalinowski" → ["Łomianki", "Adam
  // Kalinowski"].
  function splitTrailingName(value) {
    const words = value.split(" ");
    const at = words.findIndex((word, index) => index > 0 && isFirstName(word));
    if (at < 0 || HONORIFIC.test(words[0]) || isFirstName(words[0]) || words.some((word) => /\d/.test(word))) return [value];
    let start = at === words.length - 1 ? at - 1 : at;
    if (HONORIFIC.test(words[start - 1] || "")) start -= 1;
    return start >= 1 ? [words.slice(0, start).join(" "), words.slice(start).join(" ")] : [value];
  }

  /* Free text and address values cut into pieces: { text, line, kind }. The
     postal code is always a piece of its own (kind "postal"). */
  function piecesOf(segments) {
    const pieces = [];
    for (const segment of segments) {
      if (!["free", "address", "name"].includes(segment.kind) || !segment.value) continue;
      const text = segment.value
        .replace(/[()]/g, " | ")
        // "Jan Kowalski s. Adama": the father's name.
        .replace(/\s(?:s\.|syn|c\.|córka)\s+\p{Lu}\p{Ll}+/gu, " | ")
        // Between two values " - " and " / " separate; between a house and a
        // flat number ("102 / 5") they do not.
        .replace(/\s+[/-]\s+(?=\D|\d{5}|\d{2}-\d{3})/g, " | ")
        .replace(/(\D)\s+[/-]\s+/g, "$1 | ")
        // "ul.", "al." … start a new piece; so does what follows "sp. z o.o.".
        .replace(/(?<=\S)\s+(?=(?:ul|al|os|pl)\.\s|(?:ulica|aleja|aleje|osiedle|plac)\s)/giu, " | ")
        // "Warszawa, Polska Adam Kalinowski"
        .replace(/([,;|]\s*)(?:Polska|Poland|RP)\s+(?=\p{Lu})/giu, "$1")
        .replace(/((?:\bsp\.?\s*z\s*o\.?\s*o\.?|\bs\.\s?a\.|\bs\.\s?c\.|\bsp\.\s?[jk]\.))\s+(?=\p{Lu})/giu, "$1 | ")
        .replace(new RegExp(POSTAL.source, "g"), " | $1-$2 | ");
      for (const raw of text.split(/[,;|]/)) {
        const value = cleanValue(raw);
        if (!value || value === ".") continue;
        if (/^\d{2}-\d{3}$/.test(value)) {
          pieces.push({ text: value, line: segment.line, kind: "postal", labelled: segment.kind === "address" });
          continue;
        }
        // "Kolejowa 102/5 Łomianki": the town after the house number.
        const town = value.match(new RegExp(`^(.*(?:\\p{L}{3,}|[IVX]+)\\.?\\s+${HOUSE}(?:\\s*${FLAT}\\s*\\d+[A-Za-z]?)?)\\s+(?!${FLAT}(?![\\p{L}]))(\\p{L}{3,}.*)$`, "iu"));
        const parts = town && !new RegExp(`${STREET_PREFIX.source}\\d+$`, "i").test(town[1]) && !/^\d/.test(town[1]) ? [town[1], town[2]] : [value];
        // After the postal code a name may follow the town.
        const afterPostal = pieces.at(-1)?.kind === "postal" && pieces.at(-1).line === segment.line;
        for (const part of parts.flatMap(splitLeadingName).flatMap(afterPostal ? splitTrailingName : (whole) => [whole])) {
          pieces.push({ text: part, line: segment.line, kind: segment.kind });
        }
      }
    }
    return pieces;
  }

  // Without "NN-NNN": "05 092" / "05092" or a Belarusian "220030" — only when
  // a street is on the same or the neighbouring line and a town next to it.
  function findLoosePostal(pieces, used) {
    for (const [index, piece] of pieces.entries()) {
      for (const pattern of [LOOSE_POSTAL, BELARUS_POSTAL]) {
        const match = piece.text.match(pattern);
        if (!match) continue;
        const before = cleanValue(piece.text.slice(0, match.index));
        const after = cleanValue(piece.text.slice(match.index + match[0].length));
        const near = pieces.filter((other, at) => at !== index && Math.abs(other.line - piece.line) <= 1);
        const street = [before, after, ...near.map((other) => other.text)].some((value) => looksLikeStreet(value));
        const place = [before, after].some((value) => value && isPlace(stripRegion(value), { used })) || (!after && near.some((other) => other.line === piece.line && isPlace(stripRegion(other.text), { used })));
        if (!street || !place) continue;
        const parts = [
          { ...piece, text: before },
          { ...piece, text: pattern === LOOSE_POSTAL ? `${match[1]}-${match[2]}` : match[1], kind: "postal" },
          { ...piece, text: after },
        ].filter((part) => part.text);
        return [...pieces.slice(0, index), ...parts, ...pieces.slice(index + 1)];
      }
    }
    return pieces;
  }

  function recognizeAddress(segments, usedName) {
    const labelled = (kind) => segments.find((segment) => segment.kind === kind && segment.value)?.value || "";
    const used = usedName ? usedName.split(/[\s,]+/).map(fold).filter((word) => word.length > 1) : [];
    let pieces = piecesOf(segments.filter((segment) => segment.kind !== "name" || segment.value !== usedName)).filter((piece) => piece.text !== usedName);
    if (!pieces.some((piece) => piece.kind === "postal")) pieces = findLoosePostal(pieces, used);

    const anchorAt = (() => {
      const marked = pieces.findIndex((piece) => piece.kind === "postal" && piece.labelled);
      return marked >= 0 ? marked : pieces.findIndex((piece) => piece.kind === "postal");
    })();
    const anchor = pieces[anchorAt];
    const postal = (labelled("postal").match(POSTAL) || labelled("postal").match(LOOSE_POSTAL) || []).slice(1, 3).join("-") || anchor?.text || "";

    // Pieces by distance from the postal code: its own line first (after it,
    // then before it), then the lines around.
    const line = anchor?.line ?? -1;
    const same = anchor ? pieces.filter((piece, index) => index !== anchorAt && piece.line === line) : [];
    const after = anchor ? same.filter((piece) => pieces.indexOf(piece) > anchorAt) : [];
    const before = anchor ? same.filter((piece) => pieces.indexOf(piece) < anchorAt).reverse() : [];
    const onLine = (offset) => (anchor ? pieces.filter((piece) => piece.line === line + offset && piece.kind !== "postal") : []);

    // --- town
    let city = titlePlace(stripRegion(labelled("city").split(/[,;|]/)[0]));
    let cityPiece = null;
    const place = (piece, direct = false) => {
      const value = piece && stripRegion(piece.text);
      return value && isPlace(value, { used, direct }) ? value : "";
    };
    if (!city && anchor) {
      const candidates = [
        [after[0], true], [before[0], true], ...after.slice(1).map((piece) => [piece]), ...before.slice(1).map((piece) => [piece]),
      ];
      // The town alone on the next or the previous line; the line before may
      // also be one further, with the street between.
      if (!after.length) candidates.push([onLine(1)[0]]);
      candidates.push([onLine(-1).at(-1)]);
      if (onLine(-1).some((piece) => looksLikeStreet(piece.text))) candidates.push([onLine(-2).at(-1)]);
      if (after.length) candidates.push([onLine(1)[0]]);
      for (const [piece, direct] of candidates) {
        const value = place(piece, direct);
        if (value) {
          city = titlePlace(value);
          cityPiece = piece;
          break;
        }
      }
      // "05-092 Łomianki Kolejowa 102", "15-888 Białystok Jana Pawła II 21":
      // the town, then the street, without a comma.
      if (!city && after[0] && !STREET_PREFIX.test(after[0].text)) {
        const [, words = "", tail = ""] = after[0].text.match(/^((?:\p{L}[\p{L}'.-]*\s+){2,})(\d.*)$/u) || [];
        const list = words.trim().split(/\s+/);
        const length = list.length > 2 && (TOWN_FIRST.has(fold(list[0])) || TOWN_SECOND.test(fold(list[1]))) ? 2 : 1;
        const town = list.slice(0, length).join(" ");
        if (tail && isPlace(town, { used, direct: true })) {
          city = titlePlace(town);
          after[0] = { ...after[0], text: `${list.slice(length).join(" ")} ${tail}` };
        }
      }
    }

    // --- street
    let street = labelled("street");
    const house = labelled("house");
    const flat = labelled("flat");
    if (street && house && !/\d/.test(street.replace(/^\d+\s+\p{L}+/u, ""))) street = `${street} ${house}`;
    if (street && flat && !/\//.test(street)) street = `${street}/${flat.replace(/^\D+/, "")}`;
    if (street && !STREET_PREFIX.test(street)) street = `ul. ${street}`;

    if (!street) {
      const lists = anchor
        ? [[...before].reverse(), after, onLine(-1), onLine(1), onLine(-2), onLine(2)]
        : [pieces.filter((piece) => piece.kind === "address"), pieces];
      for (const list of lists) {
        const at = list.findIndex((piece) => piece !== cityPiece && looksLikeStreet(piece.text));
        if (at < 0) continue;
        street = list[at].text;
        const next = list[at + 1]?.text || "";
        // "ul. Kolejowa" and "102/5" apart (a comma or a line between them),
        // "Kolejowa 102, lok. 5".
        const following = next || pieces[pieces.indexOf(list[at]) + 1]?.text || "";
        if (!/\d/.test(street)) street = NUMBER_ONLY.test(following) ? `${street} ${following}` : street;
        else if (FLAT_ONLY.test(following)) street = `${street} ${following}`;
        if (!anchor && !city) {
          // No postal code: the town from the same line, or alone next to it.
          const from = pieces.indexOf(list[at]);
          const near = [...pieces.filter((piece) => piece.line === list[at].line), pieces[from + 1], pieces[from - 1]];
          const town = near.find((piece) => piece && piece !== list[at] && Math.abs(piece.line - list[at].line) <= 1 && place(piece, piece.kind === "address"));
          if (town) city = titlePlace(place(town, true));
        }
        break;
      }
      // "Kolejowa" / "102/5" without "ul.": a word and a number on two lines.
      if (!street && anchor) {
        const at = pieces.findIndex((piece, index) => piece.kind !== "postal" && NUMBER_ONLY.test(piece.text) && Math.abs(piece.line - line) <= 2 && pieces[index - 1] && pieces[index - 1] !== cityPiece && isPlace(pieces[index - 1].text, { used }));
        if (at > 0) street = `${pieces[at - 1].text} ${pieces[at].text}`;
      }
    }

    const locality = [postal, city].filter(Boolean).join(" ");
    // A labelled address that fits no pattern is kept as it was written.
    if (!street && !locality) return pieces.filter((piece) => piece.kind === "address").map((piece) => titlePlace(piece.text)).join(", ");
    return [street ? normalizeStreet(street, city) : "", locality].filter(Boolean).join(", ");
  }

  /* --- name ----------------------------------------------------------------- */

  function isFirstName(word) {
    return FIRST_NAMES.has(fold(word));
  }

  function surnameLike(word) {
    return SURNAME_ENDING.test(fold(word).replace(/-.*$/, "")) || word.includes("-");
  }

  // Any order, any case, middle names → "Imię Nazwisko".
  function twoWordName(raw, { reversed = false } = {}) {
    const words = cleanValue(raw)
      .replace(/[,;]/g, " ")
      .split(/\s+/)
      .filter((word) => /\p{L}/u.test(word) && !HONORIFIC.test(word));
    if (!words.length) return "";
    const capsSurname = words.findIndex((word) => word.length > 1 && word === word.toUpperCase() && word !== word.toLowerCase());
    const mixedCase = words.some((word) => word !== word.toUpperCase());
    const ordered = reversed ? [...words.slice(1), words[0]] : words;
    const titled = ordered.map(capitalizeWord);
    if (titled.length === 1) return titled[0];

    const firstIndex = titled.findIndex(isFirstName);
    let first;
    let surnames;
    if (firstIndex >= 0) {
      first = titled[firstIndex];
      const others = titled.filter((word, index) => index !== firstIndex);
      // Another first name next to the surname is a middle name: dropped.
      const notNames = others.filter((word) => !isFirstName(word));
      surnames = notNames.length ? notNames : others.slice(-1);
    } else if (!reversed && mixedCase && capsSurname >= 0) {
      // "KOWALSKA Anna": the word in capitals is the surname.
      first = titled.find((word, index) => index !== capsSurname);
      surnames = [titled[capsSurname]];
    } else if (!reversed && surnameLike(titled[0]) && !surnameLike(titled[titled.length - 1])) {
      first = titled[titled.length - 1];
      surnames = titled.slice(0, -1);
    } else {
      first = titled[0];
      surnames = titled.slice(1);
    }
    if (!surnames.length) return first;
    // Two surnames without a hyphen are one double surname — when the first name
    // is known; "Nguyen Van Anh" stays as it is written.
    return firstIndex >= 0 || surnames.length === 1 ? `${first} ${surnames.join("-")}` : titled.join(" ");
  }

  const NAME_LABELS = /^(?:klient(?:ka)?|kupujący|kupująca|zleceniodawca|nabywca|imię i nazwisko|nazwisko i imię|imię|nazwisko|dane|ja|właściciel)\s+(?=\p{Lu})/iu;

  function nameCandidate(raw, index) {
    const value = cleanValue(raw).replace(NAME_LABELS, "");
    if (!value || /[\d@]/.test(value) || STREET_PREFIX.test(value)) return null;
    const words = value.split(/\s+/);
    if (words.length < 2 || words.length > 4) return null;
    if (!words.every((word) => /^[\p{L}][\p{L}'.-]*,?$/u.test(word))) return null;
    if (CAR_MAKES.has(fold(words[0])) || words.some((word) => NOT_A_PLACE.has(word.toLowerCase()) && !isFirstName(word) && !HONORIFIC.test(word))) return null;
    const score = (words.some(isFirstName) ? 2 : 0) + (index === 0 ? 1 : 0);
    return score ? { value, score } : null;
  }

  // The name may also be cut in two: "Kalinowski, Adam", "Adam" and
  // "Kalinowski" on two lines, "Wiśniewska - Kowalczyk".
  function findName(pieces) {
    const candidates = [];
    pieces.forEach((piece, index) => {
      if (piece.kind === "postal") return;
      const found = nameCandidate(piece.text, index);
      const next = pieces[index + 1];
      if (found) {
        const second = next && next.line === piece.line && next.kind !== "postal" && /^\p{Lu}\p{L}+$/u.test(next.text) ? next.text : "";
        // A second surname after " - ", not the town.
        const double = second && /(?:ska|cka|dzka|wicz|czyk|czak)$/.test(fold(second)) && /(?:ska|cka|dzka)$/.test(fold(found.value)) && !(pieces[index + 2]?.kind === "postal");
        candidates.push(double ? { ...found, value: `${found.value}-${second}`, used: `${found.value} ${second}` } : found);
        return;
      }
      const single = (value) => /^\p{L}[\p{L}'-]+$/u.test(value || "");
      if (!next || next.kind === "postal" || Math.abs(next.line - piece.line) > 1 || !single(piece.text) || !single(next.text)) return;
      if (isFirstName(piece.text) === isFirstName(next.text)) return;
      const other = isFirstName(piece.text) ? next.text : piece.text;
      if (NOT_A_PLACE.has(other.toLowerCase()) || CAR_MAKES.has(fold(other))) return;
      candidates.push({ value: `${piece.text} ${next.text}`, score: 1.5 });
    });
    return candidates.sort((x, y) => y.score - x.score)[0] || null;
  }

  /* --- main ----------------------------------------------------------------- */

  function recognizeClient(text) {
    const cut = takeDocument(segmentize(text));
    let { segments } = cut;
    const all = segments.map((segment) => segment.value).join("\n");

    // E-mail
    const emailPattern = /[\p{L}\d_.+-]+@[\p{L}\d-]+(?:\.[\p{L}\d-]+)*\.[a-z]{2,}/iu;
    const email = (segments.find((segment) => segment.kind === "email" && emailPattern.test(segment.value))?.value.match(emailPattern) || all.match(emailPattern) || [""])[0];

    // Numbers: labelled first, then free text by number of digits.
    const numbersOf = (kind) => segments.filter((segment) => segment.kind === kind).flatMap((segment) => numbersIn(segment.value));
    const labelledPhone = numbersOf("phone").find((number) => number.kind === "phone")?.value || "";
    const labelledPesel = segments.filter((segment) => segment.kind === "pesel").map((segment) => segment.value.replace(/\D/g, "")).find((digits) => digits.length === 11);
    const labelledNip = segments.filter((segment) => segment.kind === "nip").map((segment) => segment.value.replace(/\D/g, "")).find((digits) => digits.length === 10);

    // Take e-mail and numbers out of the free text: what is left is the name
    // and the address.
    const freeNumbers = [];
    segments = segments.map((segment) => {
      if (!["free", "name", "address"].includes(segment.kind)) return segment;
      const { found, rest } = extractNumbers(segment.value.replace(new RegExp(emailPattern.source, "giu"), " | "));
      freeNumbers.push(...found);
      return { ...segment, value: cleanValue(rest) };
    });
    const pesel = labelledPesel || freeNumbers.find((number) => number.kind === "pesel")?.value || numbersOf("pesel").find((n) => n.kind === "pesel")?.value || "";
    const nip = labelledNip || freeNumbers.find((number) => number.kind === "nip")?.value || "";
    const phone = labelledPhone || freeNumbers.find((number) => number.kind === "phone" && number.value !== nip)?.value || "";

    // Name
    let name = "";
    let company = "";
    let usedName = "";
    const companySegment = segments.find((segment) => ["name", "free"].includes(segment.kind) && COMPANY_SIGNAL.test(segment.value));
    if (companySegment) {
      // Only the piece with the company form: the rest of the line may be the
      // address.
      const piece = piecesOf([companySegment]).find((part) => COMPANY_SIGNAL.test(part.text));
      company = (piece ? piece.text : companySegment.value).replace(/\s+/g, " ").trim();
      usedName = company;
    }
    const first = segments.find((segment) => segment.kind === "firstName" && segment.value)?.value || "";
    const last = segments.find((segment) => segment.kind === "lastName" && segment.value)?.value || "";
    const reversedLabel = segments.find((segment) => segment.kind === "nameReversed" && segment.value);
    const labelled = segments.find((segment) => segment.kind === "name" && segment.value && !COMPANY_SIGNAL.test(segment.value));
    const free = segments.filter((segment) => segment.kind === "free");
    if (first && last) {
      name = `${capitalizeWord(first.split(/[\s,;|]+/)[0])} ${capitalizeWord(last.split(/[\s,;|]+/)[0])}`;
      usedName ||= name;
    } else if (reversedLabel) {
      name = twoWordName(reversedLabel.value.split(/[;|]/)[0], { reversed: true });
      usedName ||= reversedLabel.value;
    } else if (labelled) {
      // "Klient: Adam Kalinowski, Kolejowa 102, 05-092 Łomianki"
      const found = findName(piecesOf([labelled]));
      const value = found ? found.value : labelled.value.split(/[;|]/)[0];
      name = twoWordName(value);
      usedName ||= found?.used || value;
    } else {
      // "Adres: Kolejowa 102, 05-092 Łomianki / Adam Kalinowski": the name may
      // stand behind another value.
      const found = findName(piecesOf(free)) || findName(piecesOf(segments.filter((segment) => segment.kind === "address")));
      if (found) {
        name = twoWordName(found.value);
        usedName ||= found.used || found.value;
      }
    }

    // Owner's rule: a NIP (10 digits) means a company, a PESEL (11) a person.
    const isCompany = Boolean(company) || Boolean(nip);
    // "Jan Kowalski Usługi Transportowe" with a NIP is the name of the firm:
    // kept as it is written.
    if (nip && !company && usedName && usedName.split(/\s+/).length > 2) company = usedName;
    let address = recognizeAddress(segments, usedName);
    // "Imię i nazwisko: Krzysztof Wójcik Kraków, ul. …, 31-621": a third word in
    // the name and no town in the address — it is the town.
    const nameWords = cleanValue(usedName).split(/\s+/).filter((word) => !HONORIFIC.test(word));
    if (!isCompany && /\d{2}-\d{3}$/.test(address) && nameWords.length > 2 && nameWords.length < 5 && isFirstName(nameWords[0]) !== isFirstName(nameWords[1]) && !isFirstName(nameWords[2])) {
      name = twoWordName(nameWords.slice(0, 2).join(" "));
      address = `${address} ${titlePlace(nameWords.slice(2).join(" "))}`;
    }

    return {
      type: isCompany ? "company" : "person",
      name: isCompany ? company || name : name,
      address,
      pesel,
      nip,
      identifier: isCompany ? nip : pesel,
      document: cut.document,
      phone,
      email,
    };
  }

  // The document as the contract prints it: "dowód osobisty ABC 123 456". The
  // number stands exactly as it is in the field; only the name of a document
  // typed in front of it is dropped.
  function documentForContract(type, number) {
    const bare = cleanValue(
      cleanValue(number).replace(/^(?:dow[oó]d(?:\s+osobisty)?|paszport|karta\s+pobytu|DO|D\.O\.)(?!\p{L})[\s:.-]*(?:(?:seria|numer|nr)(?!\p{L})[\s:.-]*)*/iu, "")
    );
    return type && bare ? `${type} ${bare}` : "";
  }

  return { recognizeClient, documentForContract, twoWordName, normalizeStreet, peselChecksumValid, segmentize, fold, CAR_MAKES, COMPANY_SIGNAL };
});
