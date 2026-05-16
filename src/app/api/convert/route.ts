import { Groq } from "groq-sdk";
const groq = new Groq({
  apiKey: process.env.GROQ_API_KEY,
});
export async function POST(req: Request) {
  try {
    const { text } = await req.json();
    if (!text || text.trim() === "") {
      return Response.json({ result: "" });
    }
    const prompt = `You are a linguistic expert in the Tajik language.
The user has provided Tajik text typed on a standard Russian keyboard layout (which lacks specific Tajik characters: Қ, Ҷ, Ҳ, Ӯ, Ғ, Ӣ).
Your job is to read the text and fix the words that need these specific Tajik letters based on context.
CRITICAL RULES:
1. Respond with ONLY the corrected text.
2. Absolutely DO NOT add any greetings, preambles, explanations, or notes.
3. Keep the exact same punctuation, spacing, formatting, and line breaks.
4. Match the capitalization perfectly (if the original word was capitalized, keep it capitalized).
Original Text:
${text}`;
    const completion = await groq.chat.completions.create({
      messages: [{ role: "user", content: prompt }],
      model: "llama3-8b-8192",
      temperature: 0.1,
    });
    const correctedText = completion.choices[0]?.message?.content || text;
    return Response.json({ result: correctedText.trim() });
  } catch (error) {
    console.error("Groq API Error:", error);
    return Response.json(
      { error: "Failed to connect to AI engine" },
      { status: 500 },
    );
  }
}
