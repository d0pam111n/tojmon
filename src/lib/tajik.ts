export const TAJIK_SPECIAL_LETTERS = ["ғ", "ӣ", "қ", "ӯ", "ҳ", "ҷ"] as const;
export type TajikLetter = (typeof TAJIK_SPECIAL_LETTERS)[number];

export const TAJIK_TO_RUSSIAN_MAP: Record<string, string> = {
  ғ: "г",
  Ғ: "Г",
  ӣ: "и",
  Ӣ: "И",
  қ: "к",
  Қ: "К",
  ӯ: "у",
  Ӯ: "У",
  ҳ: "х",
  Ҳ: "Х",
  ҷ: "ч",
  Ҷ: "Ч",
};

/**
 * Curated test examples typed in Russian layout.
 * Every example contains all 6 degraded Tajik letters:
 *   ғ→г, ӣ→и, қ→к, ӯ→у, ҳ→х, ҷ→ч
 */
export const TEST_EXAMPLES: string[] = [
  // Expected: Салом, дӯстам! Имрӯз дар боғи шаҳри Душанбе вомехӯрем. Чӣ қадар ҳавои гарм аст ва кӯдакӣ ба ёдам мерасад. Оғози кор хуб гузашт, ҷавоби саволҳоро пагоҳӣ мефиристам.
  "Салом, дустам! Имруз дар боги шахри Душанбе вомехурем. Чи кадар хавои гарм аст ва кудаки ба ёдам мерасад. Огози кор хуб гузашт, чавоби саволхоро пагохи мефиристам.",
  // Expected: Омӯзгори ҷавон барои хонандагон китоби тоҷикӣ овард. Дар ин мавзӯъ андешаи ғаниву ҷолиб ва далелҳои дақиқ ҳаст. Мо ҳамеша вақти холиро барои омӯзиш истифода мебарем.
  "Омузгори чавон барои хонандагон китоби точики овард. Дар ин мавзуъ андешаи ганиву чолиб ва далелхои дакик хаст. Мо хамеша вакти холиро барои омузиш истифода мебарем.",
  // Expected: Дар оғози баҳор кӯҳҳои Тоҷикистон сабз мешаванд. Ғаллакорон субҳӣ ба саҳро мераванд ва бо шавқи зиёд кор мекунанд. Ин ҷо табиати зебо, обҳои мусаффо ва мардуми меҳмоннавоз дорад.
  "Дар огози бахор куххои Точикистон сабз мешаванд. Галлакорон субхи ба сахро мераванд ва бо шавки зиёд кор мекунанд. Ин чо табиати зебо, обхои мусаффо ва мардуми мехмоннавоз дорад.",
  // Expected: Дӯстони азиз, имрӯз дар ҷаласа масъалаҳои муҳими таълимӣ баррасӣ шуданд. Ҳамаи пешниҳодҳо мақбул дониста шуда, барои рафъи мушкилот нақшаи равшан ва дақиқи амалӣ тасдиқ гардид.
  "Дустони азиз, имруз дар чаласа масъалахои мухими таълими барраси шуданд. Хамаи пешниходхо макбул дониста шуда, барои рафъи мушкилот накшаи равшан ва дакики амали тасдик гардид.",
];

export interface DiffToken {
  original: string;
  result: string;
  changed: boolean;
}

export function buildWordDiff(original: string, result: string): DiffToken[] {
  const splitRegex = /(\s+|[.,!?;:()"'\-–—/\\«»„“])/;
  const origParts = original.split(splitRegex);
  const resParts = result.split(splitRegex);

  if (origParts.length === resParts.length) {
    return origParts.map((part, i) => ({
      original: part,
      result: resParts[i],
      changed: part !== resParts[i],
    }));
  }

  return resParts.map((part, i) => {
    const origPart = origParts[i] ?? "";
    return {
      original: origPart,
      result: part,
      changed: part !== origPart,
    };
  });
}

export function countCharChanges(a: string, b: string): number {
  const len = Math.max(a.length, b.length);
  let changes = 0;
  for (let i = 0; i < len; i++) {
    if (a[i] !== b[i]) changes++;
  }
  return changes;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function extractTextFromFileName(name: string): string {
  return name.split(".").pop()?.toLowerCase() ?? "";
}

export async function extractTextFromBuffer(
  fileName: string,
  buffer: ArrayBuffer,
): Promise<string> {
  const ext = extractTextFromFileName(fileName);

  if (ext === "txt") {
    const utf8 = new TextDecoder("utf-8", { fatal: false }).decode(buffer);
    if ((utf8.match(/\ufffd/g) ?? []).length > 3) {
      try {
        return new TextDecoder("windows-1251").decode(buffer);
      } catch {
        return utf8;
      }
    }
    return utf8;
  }

  if (ext === "docx") {
    const mammoth = await import("mammoth");
    const result = await mammoth.extractRawText({ arrayBuffer: buffer });
    return result.value;
  }

  if (ext === "pdf") {
    const pdfjs = await import("pdfjs-dist");
    if (typeof window !== "undefined") {
      pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.mjs";
    }
    const pdf = await pdfjs.getDocument({ data: buffer }).promise;
    const pages: string[] = [];

    for (let i = 1; i <= pdf.numPages; i++) {
      const page = await pdf.getPage(i);
      const content = await page.getTextContent();
      let lastY: number | null = null;
      let pageText = "";

      for (const item of content.items) {
        if (!("str" in item)) continue;
        const y = Array.isArray(item.transform) ? item.transform[5] : null;
        if (lastY !== null && y !== null && Math.abs(y - lastY) > 4) {
          pageText += "\n";
        } else if (
          pageText &&
          !pageText.endsWith(" ") &&
          !pageText.endsWith("\n")
        ) {
          pageText += " ";
        }
        pageText += item.str;
        if (y !== null) lastY = y;
      }

      pages.push(pageText.trim());
    }

    return pages.filter(Boolean).join("\n\n");
  }

  throw new Error(ext || "?");
}
