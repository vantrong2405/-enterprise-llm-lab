import { brandImage } from "@/lib/brand";
import { loadStore } from "@/lib/store";

export async function GET(_req: Request, ctx: { params: Promise<{ which: string }> }) {
  const { which } = await ctx.params;
  if (which !== "mark" && which !== "wordmark") return new Response("not found", { status: 404 });
  const img = brandImage(loadStore().dir, which);
  if (!img) return new Response("not found", { status: 404 });
  return new Response(new Uint8Array(img.body), { headers: { "content-type": img.type, "cache-control": "public, max-age=300" } });
}
