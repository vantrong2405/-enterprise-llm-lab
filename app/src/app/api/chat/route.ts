import { chat } from "@/lib/chat";
import { todayVn } from "@/lib/plan";
import { loadStore } from "@/lib/store";

export async function POST(req: Request) {
  const body = (await req.json().catch(() => null)) as { question?: string; base?: boolean } | null;
  const question = body?.question?.trim();
  if (!question || question.length > 1000) return Response.json({ error: "question is required (max 1000 chars)" }, { status: 400 });
  const model = body?.base ? process.env.OLLAMA_BASE_MODEL : process.env.OLLAMA_MODEL;
  if (!model) return Response.json({ error: "model is not configured" }, { status: 400 });
  try {
    return Response.json(await chat(question, loadStore(), { url: process.env.OLLAMA_URL ?? "http://127.0.0.1:11434", model, today: process.env.USE_TODAY === "1" ? todayVn() : undefined }));
  } catch (e) {
    return Response.json({ error: `Could not reach the model: ${(e as Error).message}` }, { status: 502 });
  }
}
