import fs from "node:fs";
import path from "node:path";
import type { SourceInfo, ViewerDoc } from "./types";

export type Chunk = { chunk_id: string; doc_id: string; source_type: string; loc: string; cite: string; text: string };
export type QaRow = { qa_id: string; question: string; answer: string; qtype: string; split: string };
export type Store = {
  dir: string;
  chunksByCite: Map<string, Chunk[]>;
  viewer: Record<string, ViewerDoc>;
  sources: SourceInfo[];
  qa: QaRow[];
  system: string; // fixed instruction block (RULES + POLICY) placed before every question; written by the pipeline (FR-11)
  manifest: { doc_id: string; path: string; type: string }[];
};

const cache = new Map<string, Store>();
const lines = (p: string) => fs.readFileSync(p, "utf-8").split("\n").filter(Boolean).map((l) => JSON.parse(l));

export function loadStore(dir = process.env.DATA_DIR ?? path.resolve(process.cwd(), "../customers/gitlab-sample")): Store {
  const abs = path.resolve(dir);
  const hit = cache.get(abs);
  if (hit) return hit;
  const b = path.join(abs, "build");
  const chunksByCite = new Map<string, Chunk[]>();
  for (const c of lines(path.join(b, "chunks.jsonl")) as Chunk[]) chunksByCite.set(c.cite, [...(chunksByCite.get(c.cite) ?? []), c]);
  const viewer = JSON.parse(fs.readFileSync(path.join(b, "viewer.json"), "utf-8")) as Record<string, ViewerDoc>;
  const manifest = JSON.parse(fs.readFileSync(path.join(abs, "manifest.json"), "utf-8")).docs;
  const qaPath = path.join(b, "qa.jsonl");
  const qa = fs.existsSync(qaPath) ? (lines(qaPath) as QaRow[]) : [];
  const sources = Object.entries(viewer).map(([id, d]) => ({ id, type: d.type, title: d.title, file: d.file, origin: d.origin }));
  const sysPath = path.join(b, "system.txt");
  const system = fs.existsSync(sysPath) ? fs.readFileSync(sysPath, "utf-8") : "";
  const s = { dir: abs, chunksByCite, viewer, sources, qa, manifest, system };
  cache.set(abs, s);
  return s;
}

/** Only files listed in the manifest can be served (no path traversal). */
export function filePath(store: Store, id: string): string | null {
  const d = store.manifest.find((m) => m.doc_id === id);
  return d ? path.join(store.dir, d.path) : null;
}
