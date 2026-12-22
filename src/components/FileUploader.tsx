"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { FiUpload, FiFile, FiX } from "react-icons/fi";
import { extractTextFromBuffer, formatBytes } from "@/lib/tajik";
import type { UIStrings } from "@/lib/i18n";

const IMAGE_EXTS = new Set(["jpg", "jpeg", "png", "webp"]);
const SERVER_DOC_EXTS = new Set(["docx", "pptx", "pdf"]);

type FileUploaderProps = {
  strings: UIStrings;
  apiBaseUrl: string;
  onTextLoad: (text: string, fileName: string) => void;
  onConvertedFile: (blob: Blob, outputName: string) => void;
  disabled?: boolean;
  onError: (message: string) => void;
};

export default function FileUploader({
  strings,
  apiBaseUrl,
  onTextLoad,
  onConvertedFile,
  disabled = false,
  onError,
}: FileUploaderProps) {
  const [meta, setMeta] = useState<{ name: string; size: number } | null>(null);
  const [statusText, setStatusText] = useState<string | null>(null);

  const processFile = useCallback(
    async (file: File) => {
      const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
      setMeta({ name: file.name, size: file.size });

      try {
        // 1. Photos -> client-side OCR (rus) -> send recognized text to LLM
        if (IMAGE_EXTS.has(ext)) {
          setStatusText(strings.uploadOcrProgress(0));
          const { createWorker } = await import("tesseract.js");
          const worker = await createWorker("rus", 1, {
            logger: (msg) => {
              if (
                msg.status === "recognizing text" &&
                typeof msg.progress === "number"
              ) {
                setStatusText(
                  strings.uploadOcrProgress(Math.round(msg.progress * 100)),
                );
              }
            },
          });
          const { data } = await worker.recognize(file);
          await worker.terminate();

          const text = (data.text || "").trim();
          if (!text) {
            onError(strings.uploadEmptyError);
            return;
          }
          onTextLoad(text, file.name);
          return;
        }

        // 2. Formatted documents (DOCX / PPTX / PDF) -> server converts in-place
        //    preserving tables, images, styles & layout, returning the modified file!
        if (SERVER_DOC_EXTS.has(ext)) {
          setStatusText(strings.uploadConvertingFile);
          const form = new FormData();
          form.append("file", file);
          const res = await fetch(`${apiBaseUrl}/convert-file`, {
            method: "POST",
            body: form,
          });
          if (!res.ok) {
            throw new Error(`HTTP ${res.status}`);
          }
          const blob = await res.blob();
          const encodedName = res.headers.get("X-Tojmon-Filename");
          const outName = encodedName
            ? decodeURIComponent(encodedName)
            : `tojmon_${file.name}`;
          onConvertedFile(blob, outName);
          return;
        }

        // 3. Plain TXT -> extract text directly into editor
        if (ext === "txt") {
          setStatusText(strings.uploadReading);
          const buffer = await file.arrayBuffer();
          const text = await extractTextFromBuffer(file.name, buffer);
          if (!text.trim()) {
            onError(strings.uploadEmptyError);
            return;
          }
          onTextLoad(text, file.name);
          return;
        }

        onError(strings.uploadFormatError(ext || "?"));
        setMeta(null);
      } catch (err) {
        if (err instanceof Error && err.message.startsWith("HTTP ")) {
          onError(strings.llmOfflineNotice);
        } else {
          onError(strings.uploadFormatError(ext || "?"));
        }
        setMeta(null);
      } finally {
        setStatusText(null);
      }
    },
    [apiBaseUrl, onConvertedFile, onError, onTextLoad, strings],
  );

  const onDrop = useCallback(
    (accepted: File[]) => {
      if (accepted.length > 0 && !disabled && !statusText) {
        void processFile(accepted[0]);
      }
    },
    [disabled, processFile, statusText],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "text/plain": [".txt"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [
        ".docx",
      ],
      "application/vnd.openxmlformats-officedocument.presentationml.presentation":
        [".pptx"],
      "application/pdf": [".pdf"],
      "image/jpeg": [".jpg", ".jpeg"],
      "image/png": [".png"],
      "image/webp": [".webp"],
    },
    maxFiles: 1,
    disabled: disabled || Boolean(statusText),
  });

  const busy = Boolean(statusText);

  return (
    <div
      {...getRootProps()}
      className={[
        "group flex items-center justify-between gap-4 border border-dashed px-4 py-3 text-sm transition-colors cursor-pointer",
        isDragActive
          ? "border-[#0a0a0a] bg-[#f5f5f5]"
          : "border-[#d4d4d4] bg-white hover:border-[#0a0a0a]",
        disabled || busy ? "opacity-60 cursor-not-allowed" : "",
      ].join(" ")}
    >
      <input {...getInputProps()} />

      <div className="flex items-center gap-3 min-w-0">
        <FiUpload className="shrink-0 text-[#0a0a0a]" size={15} />
        <span className="truncate text-[#0a0a0a]">
          {statusText
            ? statusText
            : isDragActive
              ? strings.uploadDrop
              : strings.uploadPrompt}
        </span>
        <span className="font-mono-ui text-xs text-[#888888] hidden sm:inline">
          DOCX · PPTX · PDF · TXT · JPG/PNG
        </span>
      </div>

      {meta ? (
        <div
          className="flex items-center gap-2 shrink-0 border border-[#e5e5e5] bg-[#f7f7f7] px-2.5 py-1 text-xs"
          onClick={(e) => e.stopPropagation()}
        >
          <FiFile size={12} className="text-[#555555]" />
          <span className="max-w-[160px] truncate">{meta.name}</span>
          <span className="font-mono-ui text-[#888888]">
            {formatBytes(meta.size)}
          </span>
          <button
            type="button"
            onClick={() => setMeta(null)}
            className="text-[#888888] hover:text-[#0a0a0a] cursor-pointer"
            aria-label={strings.uploadRemoveAria}
          >
            <FiX size={13} />
          </button>
        </div>
      ) : (
        <span className="text-xs text-[#888888] shrink-0">
          {strings.uploadChoose}
        </span>
      )}
    </div>
  );
}
