import { loadStore } from "@/lib/store";

export async function GET(_: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const doc = loadStore().viewer[id];
  return doc ? Response.json(doc) : Response.json({ error: "not in the store" }, { status: 404 });
}
