import { chatStream } from "@/lib/chat";
import { todayVn } from "@/lib/plan";
import { loadStore } from "@/lib/store";

export const dynamic = "force-dynamic";

/** Server-sent events. While the model writes, only `progress` ({words}) is sent: the text stays on the server until its sources were
 * found and checked. Then ONE `result` (the answer with its sources, or the "no source" message when the cited source does not exist),
 * or `error`. When the browser closes the connection (the Stop button) req.signal aborts and so does the request to Ollama. */
export async function POST(req: Request) {
  const body = (await req.json().catch(() => null)) as { question?: string } | null;
  const question = body?.question?.trim();
  if (!question || question.length > 1000) return Response.json({ error: "question is required (max 1000 chars)" }, { status: 400 });
  const model = process.env.OLLAMA_MODEL;
  if (!model) return Response.json({ error: "model is not configured" }, { status: 400 });
  const enc = new TextEncoder();
  const stream = new ReadableStream({
    async start(ctrl) {
      const send = (event: string, data: unknown) => ctrl.enqueue(enc.encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`));
      try {
        let text = "";
        const result = await chatStream(question, loadStore(), { url: process.env.OLLAMA_URL ?? "http://127.0.0.1:11434", model, today: process.env.USE_TODAY === "1" ? todayVn() : undefined }, (t) => { text += t; send("progress", { words: text.trim().split(/\s+/).length }); }, req.signal, (stage) => send("stage", { name: stage }));
        send("result", result);
      } catch (e) {
        if (!req.signal.aborted) send("error", { error: `Không kết nối được mô hình: ${(e as Error).message}` });
      } finally {
        ctrl.close();
      }
    },
  });
  return new Response(stream, { headers: { "content-type": "text/event-stream; charset=utf-8", "cache-control": "no-cache, no-transform", "x-accel-buffering": "no" } });
}
