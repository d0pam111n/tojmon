"use client";

import { useState, useCallback } from "react";

// ─────────────────────────────────────────────────────────────────────────────
// CONVERSION ENGINE
// ─────────────────────────────────────────────────────────────────────────────
//
// Approach: dictionary-first + conservative phonological rules.
// We never blindly replace letters — that causes false positives on Russian words.
//
// Tajik phonological facts:
//   ч → ҷ  : Russian keyboard ч is used to type Tajik ҷ [dʒ]
//   х → ҳ  : Russian х is used to type Tajik ҳ [h] in most Tajik words
//   у → ӯ  : long /uː/ in Tajik is written ӯ, but typed as у
//   г → ғ  : velar fricative, context-dependent
//   к → қ  : uvular stop, before back vowels in Tajik
//   е → ё  : Tajik doesn't distinguish е/ё the same way Russian does

const TAJIK_DICT: Record<string, string> = {
  // Pronouns
  ман: "ман", ту: "ту", у: "ӯ", мо: "мо", шумо: "шумо",
  онхо: "онҳо", ин: "ин", он: "он", хамин: "ҳамин", хамон: "ҳамон",
  чи: "чӣ", ки: "ки",
  // Verbs (common forms)
  аст: "аст", нест: "нест", буд: "буд", шуд: "шуд",
  мешавад: "мешавад", мекунад: "мекунад", кард: "кард",
  гуфт: "гуфт", дид: "дид", омад: "омад", рафт: "рафт",
  гирифт: "гирифт", дод: "дод", хост: "хост", мехохам: "мехоҳам",
  мехохад: "мехоҳад", мехохем: "мехоҳем", мехоханд: "мехоҳанд",
  рафтам: "рафтам", омадам: "омадам", гуфтам: "гуфтам",
  хондам: "хондам", дидам: "дидам", кардам: "кардам",
  рафти: "рафти", омади: "омади", карди: "карди",
  мешавем: "мешавем", мешаванд: "мешаванд",
  хурдам: "хӯрдам", хурд: "хӯрд", нушид: "нӯшид", нушидам: "нӯшидам",
  // Verb infinitives
  рафтан: "рафтан", омадан: "омадан", гуфтан: "гуфтан",
  хондан: "хондан", навиштан: "навиштан", дидан: "дидан",
  шунидан: "шунидан", хурдан: "хӯрдан", нушидан: "нӯшидан",
  кардан: "кардан", шудан: "шудан", гирифтан: "гирифтан",
  додан: "додан", хостан: "хостан", будан: "будан",
  // Prepositions & conjunctions
  ва: "ва", ё: "ё", аммо: "аммо", лекин: "лекин", агар: "агар",
  чун: "чун", то: "то", аз: "аз", дар: "дар", ба: "ба", бо: "бо",
  барои: "барои", бе: "бе", баъд: "баъд", пеш: "пеш", назд: "назд",
  // Greetings
  салом: "салом", хайр: "ҳайр", ташаккур: "ташаккур",
  мархамат: "марҳамат", лутфан: "лутфан", бале: "бале", не: "не",
  бубахшед: "бубахшед", хуш: "хуш", хушомадед: "хушомадед",
  // Time words
  руз: "рӯз", рузи: "рӯзи", рузона: "рӯзона", имруз: "имрӯз",
  дируз: "дирӯз", пагох: "пагоҳ", шаб: "шаб", субх: "субҳ",
  бегох: "бегоҳ", хафта: "ҳафта", мох: "моҳ", сол: "сол",
  вакт: "вақт", замон: "замон", хозир: "ҳозир", дер: "дер",
  барвакт: "барвақт", пагохи: "пагоҳӣ", шабона: "шабона",
  // People & family
  одам: "одам", инсон: "инсон", мард: "мард", зан: "зан",
  бача: "бача", кудак: "кӯдак", духтар: "духтар", писар: "писар",
  падар: "падар", модар: "модар", бародар: "бародар", хохар: "хоҳар",
  дуст: "дӯст", дустон: "дӯстон", хамсоя: "ҳамсоя",
  хамкор: "ҳамкор", рафик: "рафиқ",
  // Places
  хона: "ҳона", хонаи: "ҳонаи", шахр: "шаҳр", шахри: "шаҳри",
  дехот: "деҳот", дех: "деҳ", кишвар: "кишвар", чой: "ҷой",
  куча: "кӯча", бозор: "бозор", мактаб: "мактаб",
  кор: "кор", бинои: "бинои", бино: "бино", хиёбон: "хиёбон",
  // Food
  нон: "нон", об: "об", гушт: "гӯшт", мева: "мева",
  сабзавот: "сабзавот", ош: "ош", чой2: "чой", шир: "шир",
  // Nature
  офтоб: "офтоб", мох2: "моҳ", ситора: "ситора", осмон: "осмон",
  замин: "замин", дарё: "дарё", кух: "кӯҳ", гул: "гул",
  дарахт: "дарахт", кух2: "кӯҳ", борон: "борон", барф: "барф",
  // Adjectives
  хуб: "хуб", бад: "бад", калон: "калон",
  нав: "нав", кухна: "куҳна", сафед: "сафед", сиёх: "сиёҳ",
  сурх: "сурх", зард: "зард", кабуд: "кабуд", сабз: "сабз",
  зебо: "зебо", гарм: "гарм", хунук: "хунук", дур: "дур",
  наздик: "наздик", баланд: "баланд", паст: "паст",
  // Numbers
  як: "як", ду: "ду", се: "се", чор: "чор", панч: "панҷ",
  шаш: "шаш", хафт: "ҳафт", хашт: "ҳашт", нух: "нӯҳ",
  дах: "даҳ", сад: "сад", хазор: "ҳазор", якум: "якум",
  дуюм: "дуюм", сеюм: "сеюм",
  // Particles & adverbs
  хам: "ҳам", хатто: "ҳатто", факат: "фақат", хеч: "ҳеҷ",
  бисёр: "бисёр", кам: "кам", зиёд: "зиёд", хеле: "хеле",
  боз: "боз", хануз: "ҳануз", дигар: "дигар", баъзан: "баъзан",
  хамеша: "ҳамеша", гох: "гоҳ", гохо: "гоҳо",
  // Education / school
  дарс: "дарс", китоб: "китоб", конспект: "конспект",
  омузгор: "омӯзгор", муаллим: "муаллим", хониш: "хониш",
  синф: "синф", имтихон: "имтиҳон", мактаб2: "мактаб",
  // Specific conversions that always apply
  чоруб: "ҷоруб", чашм: "ҷашм", чавон: "ҷавон", чанг: "ҷанг",
  чахон: "ҷаҳон", чаҳон: "ҷаҳон", чаро: "чаро",
  хуршед: "хуршед",
  // Suffixed forms (common)
  дустам: "дӯстам", дустат: "дӯстат", дусташ: "дӯсташ",
  рузам: "рӯзам", рузат: "рӯзат",
  хонаам: "ҳонаам", хонаат: "ҳонаат",
  кудакон: "кӯдакон", кухон: "кӯҳон",
  // Question words
  кучо: "кӯҷо", кадом: "кадом", кай: "кай", чанд: "чанд",
  чаро2: "чаро", чи2: "чӣ", чихел: "чӣхел",
};

// Russian words that must NOT be touched even in mixed-language text
const RUSSIAN_WORDS = new Set([
  "что","чем","чего","чему","через","человек","часть","час","число",
  "учит","учиться","ключ","луч","случай","улица","получить","ученик","учитель",
  "ночь","ночью","дочь","речь","вещь","мочь",
  "хорошо","хочу","хочет","ходит","ходить",
  "уже","нужно","нужен","нужна","нужны",
  "голос","город","горе","гора","глаза",
  "ему","его","её","ей","их","им","меня","тебя","себя",
  "при","про","для","под","над","без","над","об","обо","около",
  "все","всё","всех","всем","всеми",
  "есть","нет","да","как","так","вот",
  "был","была","были","будет","будут","буду","будем","будете",
  "один","одна","одно","много","мало","очень","совсем",
  "этот","эта","это","эти","тот","та","те",
  "который","которая","которое","которые",
  "можно","нельзя","надо","можете","могу","могут",
  "после","перед","между","через","вдоль","поперёк",
  "потому","поэтому","поэтому","однако","также","тоже",
  "если","хотя","пока","когда","где","куда","откуда",
  "сейчас","тогда","здесь","там","тут","туда","сюда",
  "снова","опять","ещё","уже","вдруг","вообще","просто",
  "думаю","думает","думать","говорю","говорит","говорить",
  "знаю","знает","знать","вижу","видит","видеть",
  "иду","идёт","идти","еду","едет","ехать",
  "делаю","делает","делать","работаю","работает","работать",
  "читаю","читает","читать","пишу","пишет","писать",
  "живу","живёт","жить","люблю","любит","любить",
  "имею","имеет","иметь","ставлю","ставит","ставить",
]);

function looksRussian(w: string): boolean {
  if (RUSSIAN_WORDS.has(w)) return true;
  // Russian morphological endings
  if (/(?:ость|ский|ская|ское|ских|ение|ания|ации|ировать|овать|евать|ться|тся|ешь|ишь|ают|яют|ют|ите|ите|ем|им|ом|ой|ей|ую|юю|ым|им|ых|их)$/.test(w)) return true;
  // Russian prefixes
  if (/^(?:при|пере|пред|после|полу|меж|между|сверх|само|авто|много)/.test(w)) return true;
  // э never appears in Tajik Cyrillic
  if (/э/.test(w)) return true;
  // ъ and ь are very rare in modern Tajik
  if (/[ъь]/.test(w)) return true;
  return false;
}

function applyTajikRules(word: string): string {
  let w = word;
  // ч → ҷ  (Tajik always uses ҷ, never ч)
  w = w.replace(/ч/g, "ҷ").replace(/Ч/g, "Ҷ");
  // х → ҳ  (Tajik h-sound, very common)
  w = w.replace(/х/g, "ҳ").replace(/Х/g, "Ҳ");
  // Conservative: don't auto-convert у→ӯ or г→ғ or к→қ for unknown words
  // Those need dictionary entries to be safe
  return w;
}

interface Token {
  original: string;
  result: string;
  changed: boolean;
  isPunct: boolean;
}

function processText(input: string): Token[] {
  const parts = input.split(/(\s+|[.,!?;:()"'\-–—\/\\«»])/);
  return parts.map((part) => {
    if (!part) return { original: "", result: "", changed: false, isPunct: true };
    if (/^[\s.,!?;:()"'\-–—\/\\«»]+$/.test(part)) {
      return { original: part, result: part, changed: false, isPunct: true };
    }

    const lower = part.toLowerCase();
    const isAllCaps = part === part.toUpperCase() && part !== part.toLowerCase();
    const isCap = !isAllCaps && part[0] === part[0].toUpperCase() && part[0] !== part[0].toLowerCase();

    // 1. Russian passthrough
    if (looksRussian(lower)) {
      return { original: part, result: part, changed: false, isPunct: false };
    }

    // 2. Dictionary
    if (TAJIK_DICT[lower] !== undefined) {
      let res = TAJIK_DICT[lower];
      if (isAllCaps) res = res.toUpperCase();
      else if (isCap) res = res[0].toUpperCase() + res.slice(1);
      return { original: part, result: res, changed: res !== part, isPunct: false };
    }

    // 3. Phonological rules for likely-Tajik unknown words
    const converted = applyTajikRules(lower);
    let res = converted;
    if (isAllCaps) res = converted.toUpperCase();
    else if (isCap) res = converted[0].toUpperCase() + converted.slice(1);

    return { original: part, result: res, changed: res !== part, isPunct: false };
  });
}

// ─────────────────────────────────────────────────────────────────────────────
// UI
// ─────────────────────────────────────────────────────────────────────────────

const EXAMPLE = "Ман дируз ба шахр рафтам. Дустам панч китоб хонд. Хафта баъд имтихон аст.";

export default function TajikConverter() {
  const [input, setInput] = useState("");
  const [tokens, setTokens] = useState<Token[]>([]);
  const [converting, setConverting] = useState(false);
  const [copied, setCopied] = useState(false);
  const [showDiff, setShowDiff] = useState(true);

  const hasOutput = tokens.length > 0;
  const outputText = tokens.map((t) => t.result).join("");
  const changedCount = tokens.filter((t) => t.changed).length;

  const run = useCallback((text: string) => {
    setConverting(true);
    setTimeout(() => {
      setTokens(processText(text));
      setConverting(false);
    }, 150);
  }, []);

  const handleConvert = () => { if (input.trim()) run(input); };
  const handleExample = () => { setInput(EXAMPLE); run(EXAMPLE); };
  const handleClear = () => { setInput(""); setTokens([]); };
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
            Русский кириллик<br />
            <em>→ Тоҷикӣ</em>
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
          <button className="tajmon-btn-ghost" onClick={handleExample}>Мисол</button>
          {hasOutput && (
            <button className="tajmon-btn-ghost tajmon-btn-dim" onClick={handleClear}>Тоза</button>
          )}
        </div>

        {hasOutput && (
          <div className="tajmon-output-wrap">
            <div className="tajmon-label-row">
              <span className="tajmon-label">
                Натиҷа
                {changedCount > 0 && (
                  <span className="tajmon-changed-badge">{changedCount} табдил</span>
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
                  className={`tajmon-text-btn ${copied ? "success" : ""}`}
                  onClick={handleCopy}
                >
                  {copied ? "Нусха шуд ✓" : "Нусха"}
                </button>
              </div>
            </div>

            <div className="tajmon-output-box">
              {showDiff
                ? tokens.map((t, i) =>
                    t.changed ? (
                      <mark key={i} className="tajmon-mark" title={`← ${t.original}`}>
                        {t.result}
                      </mark>
                    ) : (
                      <span key={i}>{t.result}</span>
                    )
                  )
                : outputText}
            </div>

            {showDiff && changedCount > 0 && (
              <p className="tajmon-hint">
                <mark className="tajmon-mark">██</mark> — табдилшуда · hover барои аслӣ
              </p>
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
              ["К → Қ", "китоб → қитоб"],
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

        /* Header */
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
        .tajmon-title em {
          font-style: italic;
          color: #9e9989;
        }

        /* Label row */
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

        /* Textarea */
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

        /* Buttons */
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

        /* Output */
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
        .tajmon-output-actions { display: flex; gap: 1rem; align-items: center; }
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
        .tajmon-text-btn.success { color: #5a8a5a; }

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
        .tajmon-mark {
          background: #fef3db;
          color: #8a6820;
          border-radius: 2px;
          padding: 0 2px;
          font-style: normal;
          cursor: help;
        }
        .tajmon-hint {
          font-family: 'DM Mono', monospace;
          font-size: 10px;
          color: #ccc8bc;
          margin: 0;
          letter-spacing: 0.04em;
        }

        /* Rules */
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
          from { opacity: 0; transform: translateY(10px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .tajmon-output-wrap { animation: fadeUp 0.25s ease both; }
      `}</style>
    </div>
  );
}