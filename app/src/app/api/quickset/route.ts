import { quickSet } from "@/lib/chat";
import { loadStore } from "@/lib/store";

export async function GET() {
  return Response.json({ cases: quickSet(loadStore()), compare: Boolean(process.env.OLLAMA_BASE_MODEL), model: process.env.OLLAMA_MODEL ?? "", system: loadStore().system });
}
