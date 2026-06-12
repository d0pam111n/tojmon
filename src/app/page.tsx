"use client";

import { useState, useCallback, lazy, Suspense } from "react";
import { convertToTajik } from "@/components/tajmon-core";
import {
  FiArrowRight,
  FiCopy,
  FiCheck,
  FiTrash2,
  FiFileText,
  FiDownload,
  FiLoader,
  FiAlertCircle,
  FiCheckCircle,
} from "react-icons/fi";

// Ленивая загрузка компонента загрузки файлов
const FileUploader = lazy(() => import("@/components/FileUploader"));

type ToastType = {
  show: boolean;
  message: string;
  type: "success" | "error";
};

export default function TajikConverter() {
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [stats, setStats] = useState({ length: 0, changes: 0 });
  const [isLoading, setIsLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [toast, setToast] = useState<ToastType>({
    show: false,
    message: "",
    type: "success",
  });

  const showToast = (
    message: string,
    type: "success" | "error" = "success",
  ) => {
    setToast({ show: true, message, type });
    setTimeout(
      () => setToast({ show: false, message: "", type: "success" }),
      2500,
    );
  };

  const handleFileLoad = (text: string, fileName: string) => {
    setInput(text);
    const result = convertToTajik(text);
    setOutput(result);

    let changes = 0;
    for (let i = 0; i < text.length; i++) {
      if (text[i] !== result[i]) changes++;
    }
    setStats({ length: result.length, changes });
  };

  const handleConvert = useCallback(async () => {
    if (!input.trim()) {
      showToast("Лутфан матн ворид кунед!", "error");
      return;
    }

    setIsLoading(true);
    await new Promise((resolve) => setTimeout(resolve, 200));

    const result = convertToTajik(input);
    setOutput(result);

    let changes = 0;
    for (let i = 0; i < input.length; i++) {
      if (input[i] !== result[i]) changes++;
    }
    setStats({ length: result.length, changes });

    showToast(`Табдил дода шуд! ${changes} тағйирот`, "success");
    setIsLoading(false);
  }, [input]);

  const handleCopy = async () => {
    if (!output) {
      showToast("Натиҷа вуҷуд надорад!", "error");
      return;
    }
    await navigator.clipboard.writeText(output);
    setCopied(true);
    showToast("Нусха гирифта шуд!", "success");
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    if (!output) return;
    const blob = new Blob([output], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `тоҷмон_${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
    showToast("Файл боргирӣ шуд!", "success");
  };

  const handleClear = () => {
    setInput("");
    setOutput("");
    setStats({ length: 0, changes: 0 });
    showToast("Ҳама тоза шуд!", "success");
  };

  const handleExample = () => {
    setInput(
      "Салом чй хел хастед? Ман имруз ба мактаб рафтам. Дустам панч китоб хонд.",
    );
    showToast("Мисол илова шуд!", "success");
  };

  return (
    <>
      <style jsx global>{`
        @import url("https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,300;400;500;600;700;800&family=Fira+Code:wght@400;500;600&display=swap");

        * {
          margin: 0;
          padding: 0;
          box-sizing: border-box;
        }

        body {
          background: linear-gradient(135deg, #f5f7fa 0%, #eef2f6 100%);
          font-family: "Inter", sans-serif;
          min-height: 100vh;
        }
      `}</style>

      <div className="min-h-screen flex items-center justify-center p-8">
        {toast.show && (
          <div
            className={`toast-message ${toast.type === "error" ? "toast-error" : "toast-success"}`}
          >
            {toast.type === "success" ? (
              <FiCheckCircle size={18} />
            ) : (
              <FiAlertCircle size={18} />
            )}
            <span>{toast.message}</span>
          </div>
        )}

        <div className="container">
          <div className="header">
            <div className="badge">
              <span className="badge-dot"></span>
              ТОҶМОН
            </div>
            <h1 className="title">
              Табдилдиҳандаи
              <span className="title-gradient"> матн</span>
            </h1>
            <p className="subtitle">
              Русский кириллик → Тоҷикӣ (Қ, Ҷ, Ҳ, Ӯ, Ғ, Ӣ)
            </p>
            
            {/* КНОПКА СКАЧИВАНИЯ APK */}
            <div className="apk-download-container">
              <a href="/tojmon.apk" download className="btn-apk">
                <FiDownload size={16} />
                Боргирии APK (Барои Android)
              </a>
            </div>
          </div>

          <Suspense
            fallback={<div className="dropzone-loading">Загрузка...</div>}
          >
            <FileUploader
              onFileLoad={handleFileLoad}
              isLoading={isLoading}
              setIsLoading={setIsLoading}
              showToast={showToast}
            />
          </Suspense>

          <div className="card">
            <div className="card-header">
              <label className="label">
                <FiFileText size={16} />
                Матни воридотӣ
              </label>
              <span className="char-count">{input.length} символ</span>
            </div>
            <textarea
              className="textarea"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Матни худро дар ин ҷо нависед ё часпонед..."
              rows={6}
            />
          </div>
          <div className="button-group">
            <button
              className="btn btn-primary"
              onClick={handleConvert}
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <FiLoader className="spinner" size={18} /> Табдил додан...
                </>
              ) : (
                <>
                  <FiArrowRight size={18} /> Табдил додан
                </>
              )}
            </button>
            <button className="btn btn-secondary" onClick={handleExample}>
              <FiFileText size={16} /> Мисол
            </button>
            <button className="btn btn-secondary" onClick={handleClear}>
              <FiTrash2 size={16} /> Тоза
            </button>
          </div>

          {/* OUTPUT SECTION */}
          {output && (
            <div className="card result-card">
              <div className="card-header">
                <label className="label">
                  <FiCheckCircle size={16} /> Натиҷа
                </label>
                <div className="result-actions">
                  <span className="stats-badge">{stats.changes} тағйирот</span>
                  <span className="stats-badge">{stats.length} символ</span>
                </div>
              </div>
              <div className="output-wrapper">
                <pre className="output-text">{output}</pre>
                <div className="output-buttons">
                  <button
                    className="copy-btn"
                    onClick={handleCopy}
                    title="Нусха гирифтан"
                  >
                    {copied ? <FiCheck size={18} /> : <FiCopy size={18} />}
                  </button>
                  <button
                    className="download-btn"
                    onClick={handleDownload}
                    title="Боргирӣ кардан"
                  >
                    <FiDownload size={18} />
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      <style jsx>{`
        .container {
          max-width: 900px;
          width: 100%;
          margin: 0 auto;
          animation: fadeIn 0.5s ease-out;
        }
        @keyframes fadeIn {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        .toast-message {
          position: fixed;
          top: 30px;
          right: 30px;
          z-index: 1000;
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 12px 20px;
          border-radius: 12px;
          font-weight: 500;
          font-size: 14px;
          animation: slideIn 0.3s ease-out;
          backdrop-filter: blur(10px);
          box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1);
          z-index: 1001;
        }
        @keyframes slideIn {
          from {
            transform: translateX(100%);
            opacity: 0;
          }
          to {
            transform: translateX(0);
            opacity: 1;
          }
        }
        .toast-success {
          background: #10b981;
          color: white;
        }
        .toast-error {
          background: #ef4444;
          color: white;
        }

        .dropzone-loading {
          background: white;
          border: 2px dashed #d1d5db;
          border-radius: 20px;
          padding: 40px;
          text-align: center;
          margin-bottom: 24px;
          color: #9ca3af;
        }

        .header {
          text-align: center;
          margin-bottom: 32px;
        }
        .badge {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          background: rgba(16, 185, 129, 0.1);
          padding: 6px 16px;
          border-radius: 100px;
          font-size: 12px;
          font-weight: 600;
          letter-spacing: 1px;
          color: #059669;
          margin-bottom: 24px;
        }
        .badge-dot {
          width: 8px;
          height: 8px;
          background: #10b981;
          border-radius: 50%;
          animation: pulse 2s infinite;
        }
        @keyframes pulse {
          0%,
          100% {
            opacity: 1;
          }
          50% {
            opacity: 0.5;
          }
        }
        .title {
          font-size: 56px;
          font-weight: 800;
          letter-spacing: -1px;
          color: #1f2937;
          margin-bottom: 16px;
        }
        .title-gradient {
          background: linear-gradient(135deg, #10b981 0%, #059669 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
        }
        .subtitle {
          color: #6b7280;
          font-size: 16px;
          margin-bottom: 16px;
        }

        /* СТИЛИ ДЛЯ КНОПКИ APK */
        .apk-download-container {
          display: flex;
          justify-content: center;
          margin-top: 14px;
        }
        .btn-apk {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          background-color: #1f2937;
          color: white;
          padding: 8px 16px;
          border-radius: 20px;
          font-size: 13px;
          font-weight: 600;
          text-decoration: none;
          transition: all 0.2s ease;
          box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        }
        .btn-apk:hover {
          background-color: #111827;
          transform: translateY(-1px);
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }

        .card {
          background: white;
          border: 1px solid #e5e7eb;
          border-radius: 16px;
          padding: 24px;
          margin-bottom: 24px;
          transition: all 0.3s ease;
          box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        }
        .card:hover {
          border-color: #10b981;
          box-shadow: 0 4px 12px rgba(16, 185, 129, 0.1);
        }
        .result-card {
          animation: fadeIn 0.4s ease-out;
        }
        .card-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 16px;
        }
        .label {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 14px;
          font-weight: 600;
          color: #374151;
        }
        .char-count {
          font-size: 12px;
          color: #9ca3af;
          font-weight: 500;
          }

        .textarea {
          width: 100%;
          padding: 16px;
          background: #f9fafb;
          border: 1px solid #e5e7eb;
          border-radius: 12px;
          color: #1f2937;
          font-family: "Fira Code", monospace;
          font-size: 14px;
          line-height: 1.6;
          resize: vertical;
          transition: all 0.3s ease;
        }
        .textarea:focus {
          outline: none;
          border-color: #10b981;
          box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.1);
        }

        .button-group {
          display: flex;
          gap: 12px;
          margin-bottom: 32px;
        }
        .btn {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          padding: 10px 20px;
          border-radius: 10px;
          font-weight: 600;
          font-size: 14px;
          cursor: pointer;
          transition: all 0.2s ease;
          border: none;
        }
        .btn-primary {
          background: linear-gradient(135deg, #10b981 0%, #059669 100%);
          color: white;
          flex: 1;
          justify-content: center;
        }
        .btn-primary:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 10px 25px -5px rgba(16, 185, 129, 0.4);
        }
        .btn-primary:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }
        .btn-secondary {
          background: white;
          color: #374151;
          border: 1px solid #e5e7eb;
        }
        .btn-secondary:hover {
          background: #f9fafb;
          border-color: #d1d5db;
          transform: translateY(-1px);
        }

        .spinner {
          animation: spin 0.6s linear infinite;
        }
        @keyframes spin {
          to {
            transform: rotate(360deg);
          }
        }

        .result-actions {
          display: flex;
          gap: 12px;
        }
        .stats-badge {
          background: rgba(16, 185, 129, 0.1);
          padding: 4px 10px;
          border-radius: 8px;
          font-size: 11px;
          font-weight: 600;
          color: #059669;
        }

        .output-wrapper {
          position: relative;
        }
        .output-text {
          font-family: "Fira Code", monospace;
          font-size: 14px;
          line-height: 1.8;
          color: #1f2937;
          background: #f9fafb;
          padding: 20px 80px 20px 20px;
          border-radius: 12px;
          white-space: pre-wrap;
          word-break: break-word;
          border: 1px solid #e5e7eb;
        }
        .output-buttons {
          position: absolute;
          top: 12px;
          right: 12px;
          display: flex;
          gap: 8px;
        }
        .copy-btn,
        .download-btn {
          background: white;
          border: 1px solid #e5e7eb;
          color: #6b7280;
          padding: 8px;
          border-radius: 8px;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        .copy-btn:hover,
        .download-btn:hover {
          background: #f3f4f6;
          border-color: #10b981;
          color: #10b981;
          transform: scale(1.05);
        }

        .footer {
          margin-top: 48px;
          padding-top: 32px;
          border-top: 1px solid #e5e7eb;
        }
        .rule-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
          gap: 12px;
          margin-bottom: 24px;
        }
        .rule-item {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 8px 12px;
          background: white;
          border: 1px solid #e5e7eb;
          border-radius: 10px;
          font-size: 13px;
        }
        .rule-from {
          font-weight: 700;
          color: #ef4444;
          font-family: monospace;
          font-size: 16px;
        }
        .rule-arrow {
          color: #9ca3af;
        }
        .rule-to {
          font-weight: 700;
          color: #10b981;
          font-family: monospace;
          font-size: 16px;
        }
        .rule-example {
          color: #9ca3af;
          font-size: 11px;
        }
        .copyright {
          text-align: center;
          color: #9ca3af;
          font-size: 12px;
        }

        @media (max-width: 768px) {
          .container {
            padding: 0;
          }
          .title {
            font-size: 36px;
          }
          .button-group {
            flex-direction: column;
          }
          .rule-grid {
            grid-template-columns: 1fr;
          }
          .output-buttons {
            position: static;
            margin-top: 12px;
            justify-content: flex-end;
          }
          .output-text {
            padding: 16px;
          }
        }
      `}</style>
    </>
  );
}