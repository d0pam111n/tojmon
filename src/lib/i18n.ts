export type Lang = "ru" | "tj";

export interface UIStrings {
  brand: string;
  apk: string;
  title: string;
  subtitle: string;
  uploadPrompt: string;
  uploadReading: string;
  uploadConvertingFile: string;
  uploadOcrProgress: (pct: number) => string;
  uploadDrop: string;
  uploadChoose: string;
  uploadRemoveAria: string;
  uploadEmptyError: string;
  uploadFormatError: (ext: string) => string;
  uploadLoaded: (name: string) => string;
  fileReadyLabel: (name: string) => string;
  fileDownloadBtn: string;
  inputLabel: string;
  charsUnit: string;
  inputPlaceholder: string;
  outputLabel: string;
  changesUnit: string;
  outputPlaceholder: string;
  diffToggle: string;
  wasLabel: string;
  copyAria: string;
  downloadAria: string;
  copiedNotice: string;
  emptyNotice: string;
  convertBtn: string;
  convertingBtn: string;
  exampleBtn: string;
  clearBtn: string;
  llmOfflineNotice: string;
}

export const UI_STRINGS: Record<Lang, UIStrings> = {
  ru: {
    brand: "Tojmon",
    apk: "APK",
    title: "Русская раскладка → Таджикский",
    subtitle: "Восстановление букв ғ, ӣ, қ, ӯ, ҳ, ҷ в таджикском тексте.",
    uploadPrompt: "Загрузить файл или фото",
    uploadReading: "Чтение файла...",
    uploadConvertingFile: "Обработка документа...",
    uploadOcrProgress: (pct) => `Распознавание текста: ${pct}%`,
    uploadDrop: "Отпустите файл",
    uploadChoose: "Выбрать",
    uploadRemoveAria: "Убрать файл",
    uploadEmptyError: "Текст не найден.",
    uploadFormatError: (ext) => `Формат .${ext} не поддерживается.`,
    uploadLoaded: (name) => `Загружено: ${name}`,
    fileReadyLabel: (name) => `Готов файл: ${name}`,
    fileDownloadBtn: "Скачать файл",
    inputLabel: "Ввод",
    charsUnit: "симв.",
    inputPlaceholder:
      "Вставьте или введите таджикский текст в русской раскладке...",
    outputLabel: "Результат",
    changesUnit: "изм.",
    outputPlaceholder: "Здесь появится исправленный текст.",
    diffToggle: "Различия",
    wasLabel: "было",
    copyAria: "Копировать результат",
    downloadAria: "Скачать результат",
    copiedNotice: "Скопировано",
    emptyNotice: "Введите текст для преобразования.",
    convertBtn: "Преобразовать",
    convertingBtn: "Обработка...",
    exampleBtn: "Пример",
    clearBtn: "Очистить",
    llmOfflineNotice: "Сервер модели недоступен.",
  },
  tj: {
    brand: "Тоҷмон",
    apk: "APK",
    title: "Аз ҳуруфи русӣ → Тоҷикӣ",
    subtitle: "Барқарор кардани ҳарфҳои ғ, ӣ, қ, ӯ, ҳ, ҷ дар матни тоҷикӣ.",
    uploadPrompt: "Бор кардани файл ё акс",
    uploadReading: "Хондани файл...",
    uploadConvertingFile: "Таҳияи ҳуҷҷат...",
    uploadOcrProgress: (pct) => `Шинохтани матн: ${pct}%`,
    uploadDrop: "Файлро гузоред",
    uploadChoose: "Интихоб",
    uploadRemoveAria: "Тоза кардани файл",
    uploadEmptyError: "Матн ёфт нашуд.",
    uploadFormatError: (ext) => `Формати .${ext} дастгирӣ намешавад.`,
    uploadLoaded: (name) => `Бор шуд: ${name}`,
    fileReadyLabel: (name) => `Файл омода аст: ${name}`,
    fileDownloadBtn: "Боргирии файл",
    inputLabel: "Воридот",
    charsUnit: "аломат",
    inputPlaceholder:
      "Матни тоҷикиро бо ҳуруфи русӣ дар ин ҷо ворид ё часпонед...",
    outputLabel: "Натиҷа",
    changesUnit: "тағйир",
    outputPlaceholder: "Дар ин ҷо матни ислоҳшуда нишон дода мешавад.",
    diffToggle: "Фарқҳо",
    wasLabel: "қаблан",
    copyAria: "Нусхабардории натиҷа",
    downloadAria: "Боргирии натиҷа",
    copiedNotice: "Нусхабардорӣ шуд",
    emptyNotice: "Лутфан матн ворид кунед.",
    convertBtn: "Табдил додан",
    convertingBtn: "Иҷро шуда истодааст...",
    exampleBtn: "Мисол",
    clearBtn: "Тоза кардан",
    llmOfflineNotice: "Сервери модел дастрас нест.",
  },
};
