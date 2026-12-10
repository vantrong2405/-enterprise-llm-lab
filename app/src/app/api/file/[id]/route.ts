import fs from "node:fs";
import { filePath, loadStore } from "@/lib/store";

/** Serves the original PDF so the browser's own viewer can open it at #page=N. Only manifest files, only PDFs. */
export async function GET(_: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const store = loadStore();
  const p = store.viewer[id]?.type === "pdf" ? filePath(store, id) : null;
  if (!p || !fs.existsSync(p)) return Response.json({ error: "not found" }, { status: 404 });
  return new Response(fs.readFileSync(p), { headers: { "content-type": "application/pdf", "content-disposition": "inline" } });
}
