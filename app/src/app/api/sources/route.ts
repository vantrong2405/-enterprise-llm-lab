import { loadStore } from "@/lib/store";

export async function GET() {
  return Response.json(loadStore().sources);
}
