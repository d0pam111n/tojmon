"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { FiCopy, FiCheck, FiDownload, FiArrowRight } from "react-icons/fi";
import { convertToTajik } from "@/components/tajmon-core";
import FileUploader from "@/components/FileUploader";
import { UI_STRINGS, type Lang } from "@/lib/i18n";
import {
  buildWordDiff,
  countCharChanges,
  TEST_EXAMPLES,
} from "@/lib/tajik";

const LANG_STORAGE_KEY = "tojmon_lang";

function getApiBaseUrl(): string {
  if (typeof window === "undefined") return "http://127.0.0.1:8000";
  // Local Next.js dev server calls FastAPI directly on 127.0.0.1:8000.
  // Behind Caddy / production domain, route through same-origin /api proxy.
  if (
    window.location.port === "3000" &&
    (window.location.hostname === "localhost" ||
      window.location.hostname === "127.0.0.1")
  ) {
    return "http://127.0.0.1:8000";
  }
  return "/api";
}

export default function HomePage() {
  const [lang, setLang] = useState<Lang>("ru");
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [showDiff, setShowDiff] = useState(true);
  const [isLoading, setIsLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [convertedFile, setConvertedFile] = useState<{
    blob: Blob;
    name: string;
  } | null>(null);
  const [apiBaseUrl, setApiBaseUrl] = useState("/api");
  const exampleIndexRef = useRef(0);

  const t = UI_STRINGS[lang];

  useEffect(() => {
    setApiBaseUrl(getApiBaseUrl());
  }, []);

  useEffect(() => {
    try {
      const saved = localStorage.getItem(LANG_STORAGE_KEY);
      if (saved === "ru" || saved === "tj") {
        setLang(saved);
      }
    } catch {
      // ignore storage errors
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang === "tj" ? "tg" : "ru";
  }, [lang]);

  const switchLang = (next: Lang) => {
    setLang(next);
    setNotice(null);
    try {
      localStorage.setItem(LANG_STORAGE_KEY, next);
    } catch {
      // ignore storage errors
    }
  };

  const flashNotice = useCallback((msg: string) => {
    setNotice(msg);
    window.setTimeout(() => {
      setNotice((prev) => (prev === msg ? null : prev));
    }, 3200);
  }, []);

  const runConvert = useCallback(
    async (text: string) => {
      if (!text.trim()) {
        flashNotice(t.emptyNotice);
        return;
      }

      setIsLoading(true);
      try {
        const res = await fetch(`${getApiBaseUrl()}/convert`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = (await res.json()) as { result?: string };
        if (typeof data.result !== "string") {
          throw new Error("invalid payload");
        }
        setOutput(data.result);
      } catch {
        setOutput(convertToTajik(text));
        flashNotice(t.llmOfflineNotice);
      } finally {
        setIsLoading(false);
      }
    },
    [flashNotice, t.emptyNotice, t.llmOfflineNotice],
  );

  const handleFileLoad = useCallback(
    (text: string, fileName: string) => {
      setConvertedFile(null);
      setInput(text);
      flashNotice(t.uploadLoaded(fileName));
      void runConvert(text);
    },
    [flashNotice, runConvert, t],
  );

  const handleConvertedFile = useCallback(
    (blob: Blob, outputName: string) => {
      setConvertedFile({ blob, name: outputName });
      flashNotice(t.fileReadyLabel(outputName));
    },
    [flashNotice, t],
  );

  const handleDownloadConverted = () => {
    if (!convertedFile) return;
    const url = URL.createObjectURL(convertedFile.blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = convertedFile.name;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleExample = () => {
    const example = TEST_EXAMPLES[exampleIndexRef.current % TEST_EXAMPLES.length];
    exampleIndexRef.current += 1;
    setInput(example);
    void runConvert(example);
  };

  const handleCopy = async () => {
    if (!output) return;
    await navigator.clipboard.writeText(output);
    setCopied(true);
    flashNotice(t.copiedNotice);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleDownload = () => {
    if (!output) return;
    const blob = new Blob([output], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `tojmon_${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleClear = () => {
    setInput("");
    setOutput("");
    setNotice(null);
  };

  const diffTokens = useMemo(() => {
    if (!output) return [];
    return buildWordDiff(input, output);
  }, [input, output]);

  const charChanges = useMemo(
    () => (output ? countCharChanges(input, output) : 0),
    [input, output],
  );

  return (
    <div className="min-h-screen bg-white text-[#0a0a0a] flex flex-col">
      <header className="border-b border-[#e5e5e5]">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-5 py-4">
          <span className="text-sm font-semibold tracking-tight uppercase">
            {t.brand}
          </span>

          <div className="flex items-center gap-3">
            <div
              className="flex border border-[#e5e5e5]"
              role="group"
              aria-label="Language"
            >
              <button
                type="button"
                onClick={() => switchLang("ru")}
                className={[
                  "px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer",
                  lang === "ru"
                    ? "bg-[#0a0a0a] text-white"
                    : "text-[#666666] hover:text-[#0a0a0a]",
                ].join(" ")}
              >
                RU
              </button>
              <button
                type="button"
                onClick={() => switchLang("tj")}
                className={[
                  "px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer",
                  lang === "tj"
                    ? "bg-[#0a0a0a] text-white"
                    : "text-[#666666] hover:text-[#0a0a0a]",
                ].join(" ")}
              >
                TJ
              </button>
            </div>

            <a
              href="/tojmon.apk"
              download
              className="inline-flex items-center gap-1.5 border border-[#e5e5e5] px-2.5 py-1 text-xs text-[#0a0a0a] hover:border-[#0a0a0a] transition-colors"
            >
              <FiDownload size={12} />
              {t.apk}
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-5 py-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight">
              {t.title}
            </h1>
            <p className="mt-1 text-sm text-[#666666]">{t.subtitle}</p>
          </div>

          {notice && (
            <div className="border border-[#0a0a0a] bg-[#0a0a0a] px-3 py-1.5 text-xs text-white shrink-0">
              {notice}
            </div>
          )}
        </div>

        <div className="space-y-4">
          <FileUploader
            strings={t}
            apiBaseUrl={apiBaseUrl}
            onTextLoad={handleFileLoad}
            onConvertedFile={handleConvertedFile}
            disabled={isLoading}
            onError={flashNotice}
          />

          {convertedFile && (
            <div className="flex flex-wrap items-center justify-between gap-3 border border-[#0a0a0a] bg-[#f7f7f7] px-4 py-3 text-sm">
              <span className="truncate font-medium text-[#0a0a0a]">
                {t.fileReadyLabel(convertedFile.name)}
              </span>
              <button
                type="button"
                onClick={handleDownloadConverted}
                className="inline-flex items-center gap-2 bg-[#0a0a0a] px-4 py-2 text-xs font-medium text-white hover:bg-[#262626] transition-colors cursor-pointer"
              >
                <FiDownload size={13} />
                {t.fileDownloadBtn}
              </button>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 border border-[#e5e5e5] divide-y md:divide-y-0 md:divide-x divide-[#e5e5e5]">
            <section className="flex flex-col">
              <div className="flex items-center justify-between border-b border-[#e5e5e5] px-4 py-2.5">
                <span className="text-[11px] uppercase tracking-wider text-[#666666]">
                  {t.inputLabel}
                </span>
                <span className="font-mono-ui text-[11px] text-[#999999]">
                  {input.length} {t.charsUnit} · Ctrl+Enter
                </span>
              </div>
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                    void runConvert(input);
                  }
                }}
                placeholder={t.inputPlaceholder}
                rows={10}
                className="w-full flex-1 resize-none bg-white p-4 text-[15px] leading-relaxed text-[#0a0a0a] placeholder:text-[#aaaaaa] focus:outline-none"
              />
            </section>

            <section className="flex flex-col bg-[#fafafa]">
              <div className="flex items-center justify-between border-b border-[#e5e5e5] px-4 py-2.5">
                <div className="flex items-center gap-3">
                  <span className="text-[11px] uppercase tracking-wider text-[#666666]">
                    {t.outputLabel}
                  </span>
                  {output && (
                    <span className="font-mono-ui text-[11px] text-[#888888]">
                      {charChanges} {t.changesUnit}
                    </span>
                  )}
                </div>

                {output && (
                  <div className="flex items-center gap-3">
                    <button
                      type="button"
                      onClick={() => setShowDiff((d) => !d)}
                      className={[
                        "text-[11px] uppercase tracking-wider cursor-pointer",
                        showDiff
                          ? "text-[#0a0a0a] underline underline-offset-4"
                          : "text-[#888888] hover:text-[#0a0a0a]",
                      ].join(" ")}
                    >
                      {t.diffToggle}
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleCopy()}
                      className="text-[#555555] hover:text-[#0a0a0a] cursor-pointer"
                      aria-label={t.copyAria}
                    >
                      {copied ? <FiCheck size={14} /> : <FiCopy size={14} />}
                    </button>
                    <button
                      type="button"
                      onClick={handleDownload}
                      className="text-[#555555] hover:text-[#0a0a0a] cursor-pointer"
                      aria-label={t.downloadAria}
                    >
                      <FiDownload size={14} />
                    </button>
                  </div>
                )}
              </div>

              <div className="flex-1 min-h-[248px] p-4 text-[15px] leading-relaxed whitespace-pre-wrap break-words text-[#0a0a0a]">
                {!output ? (
                  <span className="text-[#aaaaaa]">{t.outputPlaceholder}</span>
                ) : showDiff ? (
                  diffTokens.map((tok, i) =>
                    tok.changed ? (
                      <mark
                        key={i}
                        className="diff-mark"
                        title={`${t.wasLabel}: ${tok.original}`}
                      >
                        {tok.result}
                      </mark>
                    ) : (
                      <span key={i}>{tok.result}</span>
                    ),
                  )
                ) : (
                  output
                )}
              </div>
            </section>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void runConvert(input)}
              disabled={isLoading || !input.trim()}
              className="inline-flex items-center gap-2 bg-[#0a0a0a] px-5 py-2.5 text-sm font-medium text-white hover:bg-[#262626] disabled:opacity-40 transition-colors cursor-pointer"
            >
              {isLoading ? t.convertingBtn : t.convertBtn}
              {!isLoading && <FiArrowRight size={14} />}
            </button>

            <button
              type="button"
              onClick={handleExample}
              disabled={isLoading}
              className="border border-[#e5e5e5] bg-white px-4 py-2.5 text-sm text-[#0a0a0a] hover:border-[#0a0a0a] disabled:opacity-40 transition-colors cursor-pointer"
            >
              {t.exampleBtn}
            </button>

            {(input || output) && (
              <button
                type="button"
                onClick={handleClear}
                className="px-3 py-2.5 text-sm text-[#666666] hover:text-[#0a0a0a] transition-colors cursor-pointer"
              >
                {t.clearBtn}
              </button>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
