'use client';

import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import * as mammoth from 'mammoth';
import * as XLSX from 'xlsx';
import { FiUpload, FiFile, FiX } from 'react-icons/fi';

// Динамический импорт PDF.js только на клиенте
let pdfjsLib: any = null;

type FileUploaderProps = {
  onFileLoad: (text: string, fileName: string) => void;
  isLoading: boolean;
  setIsLoading: (loading: boolean) => void;
  showToast: (message: string, type: 'success' | 'error') => void;
};

export default function FileUploader({ onFileLoad, isLoading, setIsLoading, showToast }: FileUploaderProps) {
  const [fileName, setFileName] = useState<string | null>(null);

  // Инициализация PDF.js только когда нужна
  const initPDFJS = async () => {
    if (!pdfjsLib && typeof window !== 'undefined') {
      const pdfjs = await import('pdfjs-dist');
      pdfjsLib = pdfjs;
      pdfjsLib.GlobalWorkerOptions.workerSrc = `//cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjsLib.version}/pdf.worker.min.js`;
    }
    return pdfjsLib;
  };

  // Извлечение текста из DOCX
  const extractFromDOCX = async (file: File): Promise<string> => {
    const arrayBuffer = await file.arrayBuffer();
    const result = await mammoth.extractRawText({ arrayBuffer });
    return result.value;
  };

  // Извлечение текста из PDF
  const extractFromPDF = async (file: File): Promise<string> => {
    const pdfjs = await initPDFJS();
    if (!pdfjs) return '';
    
    const arrayBuffer = await file.arrayBuffer();
    const pdf = await pdfjs.getDocument({ data: arrayBuffer }).promise;
    let fullText = '';
    
    for (let i = 1; i <= pdf.numPages; i++) {
      const page = await pdf.getPage(i);
      const textContent = await page.getTextContent();
      const pageText = textContent.items.map((item: any) => item.str).join(' ');
      fullText += pageText + '\n';
    }
    return fullText;
  };

  // Извлечение текста из Excel
  const extractFromExcel = async (file: File): Promise<string> => {
    const arrayBuffer = await file.arrayBuffer();
    const workbook = XLSX.read(arrayBuffer);
    let allText = '';
    
    workbook.SheetNames.forEach((sheetName: string) => {
      const sheet = workbook.Sheets[sheetName];
      const data = XLSX.utils.sheet_to_json(sheet, { header: 1, defval: '' }) as any[][];
      allText += `--- ${sheetName} ---\n`;
      data.forEach((row: any[]) => {
        if (Array.isArray(row)) {
          allText += row.filter(cell => cell).join(' ') + '\n';
        }
      });
    });
    return allText;
  };

  // Извлечение текста из TXT
  const extractFromTXT = async (file: File): Promise<string> => {
    return await file.text();
  };

  const processFile = async (file: File) => {
    setIsLoading(true);
    setFileName(file.name);
    
    try {
      let extractedText = '';
      const ext = file.name.split('.').pop()?.toLowerCase();
      
      switch (ext) {
        case 'txt':
          extractedText = await extractFromTXT(file);
          break;
        case 'docx':
          extractedText = await extractFromDOCX(file);
          break;
        case 'pdf':
          extractedText = await extractFromPDF(file);
          break;
        case 'xlsx':
        case 'xls':
          extractedText = await extractFromExcel(file);
          break;
        default:
          showToast(`Формат ${ext} дастгирӣ намешавад!`, 'error');
          setIsLoading(false);
          return;
      }
      
      if (extractedText.trim()) {
        onFileLoad(extractedText, file.name);
        showToast(`✅ Файл бор шуд! ${extractedText.length} символ`, 'success');
      } else {
        showToast('Матн дар файл ёфт нашуд!', 'error');
      }
    } catch (error) {
      console.error(error);
      showToast('Хатогӣ ҳангоми хондани файл!', 'error');
    } finally {
      setIsLoading(false);
    }
  };

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0 && !isLoading) {
      processFile(acceptedFiles[0]);
    }
  }, [isLoading]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/plain': ['.txt'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx', '.xls'],
    },
    maxFiles: 1
  });

  return (
    <div {...getRootProps()} className={`dropzone ${isDragActive ? 'dropzone-active' : ''}`}>
      <input {...getInputProps()} />
      <FiUpload size={32} />
      <p className="dropzone-text">
        {isDragActive ? 'Файлро партоед...' : 'Файлро ин ҷо партоед ё клик кунед'}
      </p>
      <p className="dropzone-hint">Дастгирӣ: TXT, DOCX, PDF, XLSX</p>
      {fileName && (
        <div className="file-badge">
          <FiFile size={14} />
          <span>{fileName}</span>
          <FiX size={14} onClick={(e) => { e.stopPropagation(); setFileName(null); }} />
        </div>
      )}

      <style jsx>{`
        .dropzone {
          background: white;
          border: 2px dashed #d1d5db;
          border-radius: 20px;
          padding: 40px;
          text-align: center;
          margin-bottom: 24px;
          cursor: pointer;
          transition: all 0.3s ease;
        }
        .dropzone:hover {
          border-color: #10b981;
          background: #f0fdf4;
        }
        .dropzone-active {
          border-color: #10b981;
          background: #f0fdf4;
        }
        .dropzone-text {
          margin-top: 12px;
          font-weight: 500;
          color: #374151;
        }
        .dropzone-hint {
          font-size: 12px;
          color: #9ca3af;
          margin-top: 8px;
        }
        .file-badge {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          background: #f3f4f6;
          padding: 6px 12px;
          border-radius: 20px;
          margin-top: 16px;
          font-size: 13px;
        }
        .file-badge svg:last-child {
          cursor: pointer;
          opacity: 0.6;
        }
        .file-badge svg:last-child:hover {
          opacity: 1;
        }
      `}</style>
    </div>
  );
}