"use client";

import { useState, useCallback } from "react";

// ─────────────────────────────────────────────────────────────────────────────
// DICTIONARY
// ─────────────────────────────────────────────────────────────────────────────
const TAJIK_DICT: Record<string, string> = {
  ман: "ман",
  ту: "ту",
  у: "ӯ",
  мо: "мо",
  шумо: "шумо",
  онхо: "онҳо",
  ин: "ин",
  он: "он",
  хамин: "ҳамин",
  хамон: "ҳамон",
  чи: "чӣ",
  ки: "ки",
  аст: "аст",
  нест: "нест",
  буд: "буд",
  шуд: "шуд",
  мешавад: "мешавад",
  мекунад: "мекунад",
  кард: "кард",
  гуфт: "гуфт",
  дид: "дид",
  омад: "омад",
  рафт: "рафт",
  гирифт: "гирифт",
  дод: "дод",
  хост: "хост",
  мехохам: "мехоҳам",
  мехохад: "мехоҳад",
  мехохем: "мехоҳем",
  мехоханд: "мехоҳанд",
  рафтам: "рафтам",
  омадам: "омадам",
  гуфтам: "гуфтам",
  хондам: "хондам",
  дидам: "дидам",
  кардам: "кардам",
  рафти: "рафти",
  омади: "омади",
  карди: "карди",
  мешавем: "мешавем",
  мешаванд: "мешаванд",
  хурдам: "хӯрдам",
  хурд: "хӯрд",
  нушид: "нӯшид",
  нушидам: "нӯшидам",
  рафтан: "рафтан",
  омадан: "омадан",
  гуфтан: "гуфтан",
  хондан: "хондан",
  навиштан: "навиштан",
  дидан: "дидан",
  шунидан: "шунидан",
  хурдан: "хӯрдан",
  нушидан: "нӯшидан",
  кардан: "кардан",
  шудан: "шудан",
  гирифтан: "гирифтан",
  додан: "додан",
  хостан: "хостан",
  будан: "будан",
  ва: "ва",
  ё: "ё",
  аммо: "аммо",
  лекин: "лекин",
  агар: "агар",
  чун: "чун",
  то: "то",
  аз: "аз",
  дар: "дар",
  ба: "ба",
  бо: "бо",
  барои: "барои",
  бе: "бе",
  баъд: "баъд",
  пеш: "пеш",
  назд: "назд",
  салом: "салом",
  хайр: "ҳайр",
  ташаккур: "ташаккур",
  мархамат: "марҳамат",
  лутфан: "лутфан",
  бале: "бале",
  не: "не",
  бубахшед: "бубахшед",
  хуш: "хуш",
  хушомадед: "хушомадед",
  руз: "рӯз",
  рузи: "рӯзи",
  рузона: "рӯзона",
  имруз: "имрӯз",
  дируз: "дирӯз",
  пагох: "пагоҳ",
  шаб: "шаб",
  субх: "субҳ",
  бегох: "бегоҳ",
  хафта: "ҳафта",
  мох: "моҳ",
  сол: "сол",
  вакт: "вақт",
  замон: "замон",
  хозир: "ҳозир",
  дер: "дер",
  барвакт: "барвақт",
  пагохи: "пагоҳӣ",
  шабона: "шабона",
  одам: "одам",
  инсон: "инсон",
  мард: "мард",
  зан: "зан",
  бача: "бача",
  кудак: "кӯдак",
  духтар: "духтар",
  писар: "писар",
  падар: "падар",
  модар: "модар",
  бародар: "бародар",
  хохар: "хоҳар",
  дуст: "дӯст",
  дустон: "дӯстон",
  хамсоя: "ҳамсоя",
  хамкор: "ҳамкор",
  рафик: "рафиқ",
  хона: "ҳона",
  хонаи: "ҳонаи",
  шахр: "шаҳр",
  шахри: "шаҳри",
  дехот: "деҳот",
  дех: "деҳ",
  кишвар: "кишвар",
  чой: "ҷой",
  куча: "кӯча",
  бозор: "бозор",
  мактаб: "мактаб",
  кор: "кор",
  бино: "бино",
  хиёбон: "хиёбон",
  нон: "нон",
  об: "об",
  гушт: "гӯшт",
  мева: "мева",
  сабзавот: "сабзавот",
  ош: "ош",
  шир: "шир",
  офтоб: "офтоб",
  ситора: "ситора",
  осмон: "осмон",
  замин: "замин",
  дарё: "дарё",
  кух: "кӯҳ",
  гул: "гул",
  дарахт: "дарахт",
  борон: "борон",
  барф: "барф",
  хуб: "хуб",
  бад: "бад",
  калон: "калон",
  кухна: "куҳна",
  сафед: "сафед",
  сиёх: "сиёҳ",
  сурх: "сурх",
  зард: "зард",
  кабуд: "кабуд",
  сабз: "сабз",
  зебо: "зебо",
  гарм: "гарм",
  хунук: "хунук",
  дур: "дур",
  наздик: "наздик",
  баланд: "баланд",
  паст: "паст",
  як: "як",
  ду: "ду",
  се: "се",
  чор: "чор",
  панч: "панҷ",
  шаш: "шаш",
  хафт: "ҳафт",
  хашт: "ҳашт",
  нух: "нӯҳ",
  дах: "даҳ",
  сад: "сад",
  хазор: "ҳазор",
  якум: "якум",
  дуюм: "дуюм",
  сеюм: "сеюм",
  хам: "ҳам",
  хатто: "ҳатто",
  факат: "фақат",
  хеч: "ҳеҷ",
  бисёр: "бисёр",
  кам: "кам",
  зиёд: "зиёд",
  хеле: "хеле",
  боз: "боз",
  хануз: "ҳануз",
  дигар: "дигар",
  баъзан: "баъзан",
  хамеша: "ҳамеша",
  гох: "гоҳ",
  гохо: "гоҳо",
  дарс: "дарс",
  китоб: "китоб",
  конспект: "конспект",
  омузгор: "омӯзгор",
  муаллим: "муаллим",
  хониш: "хониш",
  синф: "синф",
  имтихон: "имтиҳон",
  чоруб: "ҷоруб",
  чашм: "ҷашм",
  чавон: "ҷавон",
  чанг: "ҷанг",
  чахон: "ҷаҳон",
  чаро: "чаро",
  хуршед: "хуршед",
  кудакон: "кӯдакон",
  кучо: "кӯҷо",
  кадом: "кадом",
  кай: "кай",
  чанд: "чанд",
  чихел: "чӣхел",
  хон: "хон",
  нав: "нав",
};

// ─────────────────────────────────────────────────────────────────────────────
// RUSSIAN PASSTHROUGH
// ─────────────────────────────────────────────────────────────────────────────

const RUSSIAN_WORDS = new Set([
  "что",
  "чем",
  "чего",
  "чему",
  "через",
  "человек",
  "часть",
  "час",
  "число",
  "учит",
  "учиться",
  "ключ",
  "луч",
  "случай",
  "улица",
  "получить",
  "ученик",
  "учитель",
  "ночь",
  "ночью",
  "дочь",
  "речь",
  "вещь",
  "мочь",
  "хорошо",
  "хочу",
  "хочет",
  "ходит",
  "ходить",
  "уже",
  "нужно",
  "нужен",
  "нужна",
  "нужны",
  "голос",
  "город",
  "горе",
  "гора",
  "глаза",
  "ему",
  "его",
  "её",
  "ей",
  "их",
  "им",
  "меня",
  "тебя",
  "себя",
  "при",
  "про",
  "для",
  "под",
  "над",
  "без",
  "об",
  "обо",
  "около",
  "все",
  "всё",
  "всех",
  "всем",
  "всеми",
  "есть",
  "нет",
  "да",
  "как",
  "так",
  "вот",
  "был",
  "была",
  "были",
  "будет",
  "будут",
  "буду",
  "будем",
  "будете",
  "один",
  "одна",
  "одно",
  "много",
  "мало",
  "очень",
  "совсем",
  "этот",
  "эта",
  "это",
  "эти",
  "тот",
  "та",
  "те",
  "который",
  "которая",
  "которое",
  "которые",
  "можно",
  "нельзя",
  "надо",
  "можете",
  "могу",
  "могут",
  "после",
  "перед",
  "между",
  "через",
  "вдоль",
  "поперёк",
  "потому",
  "поэтому",
  "однако",
  "также",
  "тоже",
  "если",
  "хотя",
  "пока",
  "когда",
  "где",
  "куда",
  "откуда",
  "сейчас",
  "тогда",
  "здесь",
  "там",
  "тут",
  "туда",
  "сюда",
  "снова",
  "опять",
  "ещё",
  "уже",
  "вдруг",
  "вообще",
  "просто",
  "думаю",
  "думает",
  "думать",
  "говорю",
  "говорит",
  "говорить",
  "знаю",
  "знает",
  "знать",
  "вижу",
  "видит",
  "видеть",
  "иду",
  "идёт",
  "идти",
  "еду",
  "едет",
  "ехать",
  "делаю",
  "делает",
  "делать",
  "работаю",
  "работает",
  "работать",
  "читаю",
  "читает",
  "читать",
  "пишу",
  "пишет",
  "писать",
  "живу",
  "живёт",
  "жить",
  "люблю",
  "любит",
  "любить",
]);

function looksRussian(w: string): boolean {
  if (RUSSIAN_WORDS.has(w)) return true;
  if (
    /(?:ость|ский|ская|ское|ских|ение|ания|ации|ировать|овать|евать|ться|тся|ешь|ишь|ают|яют|ите|ем|им|ом|ой|ей|ую|юю|ым|их)$/.test(
      w,
    )
  )
    return true;
  if (/^(?:при|пере|пред|после|полу|меж|между|сверх|само|авто|много)/.test(w))
    return true;
  if (/[эъь]/.test(w)) return true;
  return false;
}

// ─────────────────────────────────────────────────────────────────────────────
// MORPHOLOGICAL SUFFIX ANALYSIS
// Tajik nouns/adjectives/verbs take many suffixes.
// We strip them, convert the stem, then reattach.
// ─────────────────────────────────────────────────────────────────────────────

// Ordered longest-first so we strip the right suffix
const TAJIK_SUFFIXES: Array<{ suffix: string; keep: string }> = [
  // Verb person endings
  { suffix: "идаам", keep: "ида" },
  { suffix: "идаат", keep: "ида" },
  { suffix: "идааст", keep: "ида" },
  { suffix: "идааш", keep: "ида" },
  { suffix: "идаем", keep: "ида" },
  { suffix: "идаед", keep: "ида" },
  { suffix: "иданд", keep: "ида" },
  // Plural / genitive
  { suffix: "хоям", keep: "хо" },
  { suffix: "хоят", keep: "хо" },
  { suffix: "хояш", keep: "хо" },
  { suffix: "хоро", keep: "хо" },
  { suffix: "хои", keep: "хо" },
  { suffix: "хоям", keep: "хо" },
  // Common noun suffixes
  { suffix: "гон", keep: "гон" },
  { suffix: "он", keep: "он" },
  { suffix: "ён", keep: "ён" },
  // Possessive / ezafe
  { suffix: "ашон", keep: "ашон" },
  { suffix: "атон", keep: "атон" },
  { suffix: "аман", keep: "аман" },
  { suffix: "аш", keep: "аш" },
  { suffix: "ат", keep: "ат" },
  { suffix: "ам", keep: "ам" },
  // Object marker
  { suffix: "ро", keep: "ро" },
  // Ezafe
  { suffix: "и", keep: "и" },
];

/**
 * Try to match a word via morphological decomposition:
 * strip a suffix → look up stem in dict → convert stem → reattach suffix.
 * Returns converted word or null if no match found.
 */
function morphLookup(lower: string): string | null {
  for (const { suffix, keep } of TAJIK_SUFFIXES) {
    if (lower.length <= suffix.length) continue;
    if (lower.endsWith(suffix)) {
      const stem = lower.slice(0, lower.length - suffix.length);
      if (stem.length < 2) continue;
      if (TAJIK_DICT[stem] !== undefined) {
        return TAJIK_DICT[stem] + keep;
      }
    }
  }
  return null;
}

// ─────────────────────────────────────────────────────────────────────────────
// PHONOLOGICAL RULES (last resort for unknown words)
// Applied only when no dictionary/morph match exists.
// These are always safe — ч→ҷ and х→ҳ apply universally in Tajik.
// ─────────────────────────────────────────────────────────────────────────────

function applyPhonologicalRules(word: string): string {
  let w = word;
  // ч → ҷ
  w = w.replace(/ч/g, "ҷ").replace(/Ч/g, "Ҷ");
  // х → ҳ
  w = w.replace(/х/g, "ҳ").replace(/Х/g, "Ҳ");
  return w;
}

// ─────────────────────────────────────────────────────────────────────────────
// MAIN PROCESSING PIPELINE
// For every word:
//   1. Russian passthrough
//   2. Exact dictionary match
//   3. Morphological decomposition (stem + suffix)
//   4. Phonological rules fallback
// ─────────────────────────────────────────────────────────────────────────────

interface Token {
  original: string;
  result: string;
  changed: boolean;
  isPunct: boolean;
  method?: "dict" | "morph" | "phono" | "pass" | "ai";
}

function restoreCase(original: string, converted: string): string {
  if (!original || !converted) return converted;
  const isAllCaps =
    original === original.toUpperCase() && original !== original.toLowerCase();
  const isCap =
    !isAllCaps &&
    original[0] === original[0].toUpperCase() &&
    original[0] !== original[0].toLowerCase();
  if (isAllCaps) return converted.toUpperCase();
  if (isCap) return converted[0].toUpperCase() + converted.slice(1);
  return converted;
}

function processToken(part: string): Token {
  if (!part) return { original: "", result: "", changed: false, isPunct: true };

  // Punctuation / whitespace
  if (/^[\s.,!?;:()"'\-–—\/\\«»\d]+$/.test(part)) {
    return { original: part, result: part, changed: false, isPunct: true };
  }

  const lower = part.toLowerCase();

  // 1. Russian passthrough
  if (looksRussian(lower)) {
    return {
      original: part,
      result: part,
      changed: false,
      isPunct: false,
      method: "pass",
    };
  }

  // 2. Exact dictionary match
  if (TAJIK_DICT[lower] !== undefined) {
    const res = restoreCase(part, TAJIK_DICT[lower]);
    return {
      original: part,
      result: res,
      changed: res !== part,
      isPunct: false,
      method: "dict",
    };
  }

  // 3. Morphological decomposition
  const morphResult = morphLookup(lower);
  if (morphResult !== null) {
    const res = restoreCase(part, morphResult);
    return {
      original: part,
      result: res,
      changed: res !== part,
      isPunct: false,
      method: "morph",
    };
  }

  // 4. Phonological rules (ч→ҷ, х→ҳ always valid for Tajik)
  const phonoLower = applyPhonologicalRules(lower);
  const res = restoreCase(part, phonoLower);
  const method = res !== part ? "phono" : "pass";
  return {
    original: part,
    result: res,
    changed: res !== part,
    isPunct: false,
    method,
  };
}

function processText(input: string): Token[] {
  const parts = input.split(/(\s+|[.,!?;:()"'\-–—\/\\«»])/);
  return parts.map(processToken);
}

// ─────────────────────────────────────────────────────────────────────────────
// UI
// ─────────────────────────────────────────────────────────────────────────────

const EXAMPLE =
  "Ман дируз ба шахр рафтам. Дустам панч китоб хонд. Хафта баъд имтихон аст.";

const CopyIcon = ({ size = 14 }: { size?: number }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 16 16"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
  >
    <rect
      x="5.5"
      y="5.5"
      width="8"
      height="9"
      rx="1"
      stroke="currentColor"
      strokeWidth="1.2"
    />
    <path
      d="M2.5 10.5V3a.5.5 0 0 1 .5-.5h7.5"
      stroke="currentColor"
      strokeWidth="1.2"
      strokeLinecap="round"
    />
  </svg>
);

const CheckIcon = ({ size = 14 }: { size?: number }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 16 16"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
  >
    <path
      d="M3 8l3.5 3.5L13 5"
      stroke="currentColor"
      strokeWidth="1.4"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

export default function TajikConverter() {
  const [input, setInput] = useState("");
  const [tokens, setTokens] = useState<Token[]>([]);
  const [converting, setConverting] = useState(false);
  const [copied, setCopied] = useState(false);
  const [showDiff, setShowDiff] = useState(true);

  const hasOutput = tokens.length > 0;
  const outputText = tokens.map((t) => t.result).join("");
  const changedCount = tokens.filter((t) => t.changed).length;

  const dictCount = tokens.filter((t) => t.method === "dict").length;
  const morphCount = tokens.filter((t) => t.method === "morph").length;
  const phonoCount = tokens.filter((t) => t.method === "phono").length;
  const aiCount = tokens.filter((t) => t.method === "ai").length;

  const run = useCallback(async (text: string) => {
    setConverting(true);

    try {
      const res = await fetch("/api/convert", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });

      const data = await res.json();

      if (data.error) throw new Error(data.error);

      const correctedText = data.result;

      const origParts = text.split(/(\s+|[.,!?;:()"'\-–—\/\\«»])/);
      const newParts = correctedText.split(/(\s+|[.,!?;:()"'\-–—\/\\«»])/);

      const aiTokens: Token[] = origParts.map((part, i) => {
        const resultPart = newParts[i] || part;
        const isPunct = /^[\s.,!?;:()"'\-–—\/\\«»\d]+$/.test(part);
        const changed = part !== resultPart;

        return {
          original: part,
          result: resultPart,
          changed,
          isPunct,
          method: changed ? "ai" : "pass",
        };
      });

      setTokens(aiTokens);
    } catch (error) {
      console.error("Groq API failed, falling back to local algorithm:", error);
      setTokens(processText(text));
    } finally {
      setConverting(false);
    }
  }, []);

  const handleConvert = () => {
    if (input.trim()) run(input);
  };
  const handleExample = () => {
    setInput(EXAMPLE);
    run(EXAMPLE);
  };
  const handleClear = () => {
    setInput("");
    setTokens([]);
  };
  const handleCopy = async () => {
    if (!outputText) return;
    await navigator.clipboard.writeText(outputText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) handleConvert();
  };

  return (
    <div className="tajmon-root">
      <div className="tajmon-container">
        <header className="tajmon-header">
          <span className="tajmon-tag">Тоҷмон</span>
          <h1 className="tajmon-title">
            Русский кириллик
            <br />
            <em>→ Тоҷикӣ</em>
            {aiCount > 0 && (
              <span className="tajmon-stat tajmon-stat--ai">
                <span className="tajmon-swatch" />
                ақли сунъӣ (AI): {aiCount}
              </span>
            )}
          </h1>
        </header>

        <div className="tajmon-field">
          <div className="tajmon-label-row">
            <span className="tajmon-label">Матн</span>
            <span className="tajmon-meta">{input.length} · Ctrl+Enter</span>
          </div>
          <textarea
            className="tajmon-textarea"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="Матни худро дар ин ҷо нависед..."
            rows={5}
          />
        </div>

        <div className="tajmon-actions">
          <button
            className="tajmon-btn-primary"
            onClick={handleConvert}
            disabled={converting || !input.trim()}
          >
            {converting ? "Табдил..." : "Табдил додан →"}
          </button>
          <button className="tajmon-btn-ghost" onClick={handleExample}>
            Мисол
          </button>
          {hasOutput && (
            <button
              className="tajmon-btn-ghost tajmon-btn-dim"
              onClick={handleClear}
            >
              Тоза
            </button>
          )}
        </div>

        {hasOutput && (
          <div className="tajmon-output-wrap">
            <div className="tajmon-label-row">
              <span className="tajmon-label">
                Натиҷа
                {changedCount > 0 && (
                  <span className="tajmon-changed-badge">
                    {changedCount} табдил
                  </span>
                )}
              </span>
              <div className="tajmon-output-actions">
                <button
                  className={`tajmon-text-btn ${showDiff ? "active" : ""}`}
                  onClick={() => setShowDiff(!showDiff)}
                >
                  Фарқ
                </button>
                <button
                  className={`tajmon-icon-btn ${copied ? "success" : ""}`}
                  onClick={handleCopy}
                  title={copied ? "Нусха шуд" : "Нусха гирифтан"}
                >
                  {copied ? <CheckIcon /> : <CopyIcon />}
                </button>
              </div>
            </div>

            <div className="tajmon-output-box">
              {showDiff
                ? tokens.map((t, i) =>
                    t.changed ? (
                      <mark
                        key={i}
                        className={`tajmon-mark tajmon-mark--${t.method}`}
                        title={`← ${t.original} (${t.method})`}
                      >
                        {t.result}
                      </mark>
                    ) : (
                      <span key={i}>{t.result}</span>
                    ),
                  )
                : outputText}
            </div>

            {showDiff && changedCount > 0 && (
              <div className="tajmon-stats">
                {dictCount > 0 && (
                  <span className="tajmon-stat tajmon-stat--dict">
                    <span className="tajmon-swatch" />
                    луғат: {dictCount}
                  </span>
                )}
                {morphCount > 0 && (
                  <span className="tajmon-stat tajmon-stat--morph">
                    <span className="tajmon-swatch" />
                    морфология: {morphCount}
                  </span>
                )}
                {phonoCount > 0 && (
                  <span className="tajmon-stat tajmon-stat--phono">
                    <span className="tajmon-swatch" />
                    фонология: {phonoCount}
                  </span>
                )}
                <span className="tajmon-hint-sep">· hover барои аслӣ</span>
              </div>
            )}
          </div>
        )}

        <div className="tajmon-rules">
          <span className="tajmon-label">Қоидаҳо</span>
          <div className="tajmon-rules-grid">
            {[
              ["Ч → Ҷ", "чашм → ҷашм"],
              ["Х → Ҳ", "хайр → ҳайр"],
              ["У → Ӯ", "руз → рӯз"],
              ["К → Қ", "вақт"],
              ["Г → Ғ", "ғайр"],
            ].map(([rule, ex]) => (
              <div key={rule} className="tajmon-rule-card">
                <div className="tajmon-rule-name">{rule}</div>
                <div className="tajmon-rule-ex">{ex}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=DM+Mono:ital,wght@0,300;0,400;0,500;1,300&display=swap');

        .tajmon-root {
          min-height: 100vh;
          background: #f7f6f2;
          display: flex;
          justify-content: center;
          align-items: flex-start;
          padding: 6vh 1.25rem 5rem;
        }
        .tajmon-container {
          width: 100%;
          max-width: 580px;
          display: flex;
          flex-direction: column;
          gap: 1.75rem;
        }

        .tajmon-header { display: flex; flex-direction: column; gap: 0.5rem; }
        .tajmon-tag {
          font-family: 'DM Mono', monospace;
          font-size: 10px;
          letter-spacing: 0.2em;
          text-transform: uppercase;
          color: #b0ac9e;
        }
        .tajmon-title {
          font-family: 'Instrument Serif', Georgia, serif;
          font-size: clamp(30px, 7vw, 46px);
          font-weight: 400;
          color: #1c1b18;
          margin: 0;
          line-height: 1.1;
          letter-spacing: -0.02em;
        }
        .tajmon-title em { font-style: italic; color: #9e9989; }

        .tajmon-label-row {
          display: flex;
          align-items: baseline;
          justify-content: space-between;
          margin-bottom: 0.4rem;
        }
        .tajmon-label {
          font-family: 'DM Mono', monospace;
          font-size: 10px;
          letter-spacing: 0.16em;
          text-transform: uppercase;
          color: #b0ac9e;
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }
        .tajmon-meta {
          font-family: 'DM Mono', monospace;
          font-size: 10px;
          color: #ccc8bc;
          letter-spacing: 0.06em;
        }

        .tajmon-field { display: flex; flex-direction: column; }
        .tajmon-textarea {
          font-family: 'DM Mono', monospace;
          font-size: 14px;
          line-height: 1.75;
          color: #1c1b18;
          background: #fff;
          border: 1px solid #e4e1d8;
          border-radius: 6px;
          padding: 0.875rem 1rem;
          resize: vertical;
          outline: none;
          width: 100%;
          box-sizing: border-box;
          transition: border-color 0.12s;
        }
        .tajmon-textarea::placeholder { color: #ccc8bc; }
        .tajmon-textarea:focus { border-color: #1c1b18; }

        .tajmon-actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
        .tajmon-btn-primary {
          font-family: 'DM Mono', monospace;
          font-size: 12px;
          letter-spacing: 0.06em;
          padding: 0.55rem 1.25rem;
          background: #1c1b18;
          color: #f7f6f2;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          transition: opacity 0.12s;
        }
        .tajmon-btn-primary:disabled { opacity: 0.35; cursor: not-allowed; }
        .tajmon-btn-primary:not(:disabled):hover { opacity: 0.85; }
        .tajmon-btn-ghost {
          font-family: 'DM Mono', monospace;
          font-size: 12px;
          letter-spacing: 0.06em;
          padding: 0.55rem 1.1rem;
          background: transparent;
          color: #9e9989;
          border: 1px solid #e4e1d8;
          border-radius: 4px;
          cursor: pointer;
          transition: border-color 0.12s, color 0.12s;
        }
        .tajmon-btn-ghost:hover { border-color: #b0ac9e; color: #1c1b18; }
        .tajmon-btn-dim { color: #ccc8bc; }

        .tajmon-output-wrap { display: flex; flex-direction: column; gap: 0.5rem; }
        .tajmon-changed-badge {
          font-family: 'DM Mono', monospace;
          font-size: 9px;
          letter-spacing: 0.1em;
          text-transform: uppercase;
          color: #a07c3a;
          background: #fef3db;
          border-radius: 2px;
          padding: 1px 5px;
        }
        .tajmon-output-actions { display: flex; gap: 0.75rem; align-items: center; }
        .tajmon-text-btn {
          font-family: 'DM Mono', monospace;
          font-size: 10px;
          letter-spacing: 0.12em;
          text-transform: uppercase;
          background: none;
          border: none;
          cursor: pointer;
          color: #ccc8bc;
          padding: 0;
          transition: color 0.12s;
        }
        .tajmon-text-btn:hover { color: #1c1b18; }
        .tajmon-text-btn.active { color: #1c1b18; }

        .tajmon-icon-btn {
          display: flex;
          align-items: center;
          justify-content: center;
          width: 28px;
          height: 28px;
          background: transparent;
          border: 1px solid #e4e1d8;
          border-radius: 4px;
          cursor: pointer;
          color: #b0ac9e;
          transition: color 0.12s, border-color 0.12s, background 0.12s;
          padding: 0;
        }
        .tajmon-icon-btn:hover { color: #1c1b18; border-color: #b0ac9e; }
        .tajmon-icon-btn.success {
          color: #5a8a5a;
          border-color: #aacfaa;
          background: #f0f8f0;
        }

        .tajmon-output-box {
          font-family: 'DM Mono', monospace;
          font-size: 14px;
          line-height: 1.85;
          color: #1c1b18;
          background: #fff;
          border: 1px solid #e4e1d8;
          border-radius: 6px;
          padding: 0.875rem 1rem;
          min-height: 5rem;
          white-space: pre-wrap;
          word-break: break-word;
        }

        /* colour-coded marks by conversion method */
        .tajmon-mark {
          border-radius: 2px;
          padding: 0 2px;
          font-style: normal;
          cursor: help;
        }
        .tajmon-mark--dict  { background: #fef3db; color: #8a6820; }
        .tajmon-mark--morph { background: #e8f0fe; color: #3050a0; }
        .tajmon-mark--phono { background: #edf7ed; color: #3a7a3a; }
        .tajmon-mark--ai    { background: #f0e6ff; color: #5e30a0; }
        /* stats row */
        .tajmon-stats {
          display: flex;
          align-items: center;
          gap: 0.75rem;
          flex-wrap: wrap;
        }
        .tajmon-stat {
          font-family: 'DM Mono', monospace;
          font-size: 10px;
          color: #9e9989;
          display: flex;
          align-items: center;
          gap: 4px;
          letter-spacing: 0.04em;
        }
        .tajmon-swatch {
          display: inline-block;
          width: 8px;
          height: 8px;
          border-radius: 2px;
        }
        .tajmon-stat--dict  .tajmon-swatch { background: #f5d97a; }
        .tajmon-stat--morph .tajmon-swatch { background: #8aaaf0; }
        .tajmon-stat--phono .tajmon-swatch { background: #7abf7a; }
        .tajmon-stat--ai    .tajmon-swatch { background: #b08af0; }
        .tajmon-hint-sep {
          font-family: 'DM Mono', monospace;
          font-size: 10px;
          color: #ccc8bc;
          letter-spacing: 0.04em;
        }

        .tajmon-rules {
          border-top: 1px solid #e4e1d8;
          padding-top: 1.25rem;
          display: flex;
          flex-direction: column;
          gap: 0.75rem;
        }
        .tajmon-rules-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(90px, 1fr));
          gap: 6px;
        }
        .tajmon-rule-card {
          background: #fff;
          border: 1px solid #e4e1d8;
          border-radius: 4px;
          padding: 0.5rem 0.65rem;
        }
        .tajmon-rule-name {
          font-family: 'DM Mono', monospace;
          font-size: 12px;
          font-weight: 500;
          color: #1c1b18;
          margin-bottom: 2px;
        }
        .tajmon-rule-ex {
          font-family: 'DM Mono', monospace;
          font-size: 10px;
          color: #b0ac9e;
          letter-spacing: 0.02em;
        }

        @keyframes fadeUp {
          from { opacity: 0; transform: translateY(8px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        .tajmon-output-wrap { animation: fadeUp 0.22s ease both; }
      `}</style>
    </div>
  );
}
