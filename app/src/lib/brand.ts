import fs from "node:fs";
import path from "node:path";

/** Branding of one customer, read from customers/<name>/brand.json (optional). Logos live in customers/<name>/brand/. */
export type Brand = {
  name: string; short: string; tagline: string; motto: string;
  examples: string[]; // sample questions on the welcome screen (optional; the exam is used when empty)
  theme: string; // visual style: "luc-bao", "tomosia"... see globals.css; anything else gets the neutral style
  color: string; colorStrong: string; headerBg: string; // accent, accent for buttons and text (darker, readable on white), header background
  mark: string | null; wordmark: string | null; // file names inside brand/
};

export const DEFAULT_BRAND: Brand = {
  name: "Trợ lý hỏi đáp", short: "", tagline: "Hỏi về tài liệu của doanh nghiệp", motto: "", examples: [], theme: "default",
  color: "#4f7df3", colorStrong: "#1f4fd6", headerBg: "#161a21", mark: null, wordmark: null,
};

const HEX = /^#[0-9a-fA-F]{6}$/;
const MIME: Record<string, string> = { ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif" };

export function loadBrand(dir: string): Brand {
  const file = path.join(path.resolve(dir), "brand.json");
  if (!fs.existsSync(file)) return DEFAULT_BRAND;
  const j = JSON.parse(fs.readFileSync(file, "utf-8")) as Partial<Brand>;
  const color = (v: unknown, d: string) => (typeof v === "string" && HEX.test(v) ? v : d);
  const name = (v: unknown, d: string | null) => (typeof v === "string" && /^[\w.-]+$/.test(v) && path.basename(v) === v ? v : d); // a bare file name, never a path
  return {
    name: j.name || DEFAULT_BRAND.name, short: j.short ?? "", tagline: j.tagline || DEFAULT_BRAND.tagline, motto: j.motto ?? "",
    examples: Array.isArray(j.examples) ? j.examples.filter((q): q is string => typeof q === "string" && q.length > 0 && q.length <= 200).slice(0, 8) : [],
    theme: typeof j.theme === "string" && /^[a-z-]{1,20}$/.test(j.theme) ? j.theme : "default",
    color: color(j.color, DEFAULT_BRAND.color), colorStrong: color(j.colorStrong, DEFAULT_BRAND.colorStrong), headerBg: color(j.headerBg, DEFAULT_BRAND.headerBg),
    mark: name(j.mark, null), wordmark: name(j.wordmark, null),
  };
}

/** The bytes and type of one logo file, or null. Only the two file names named in brand.json inside brand/ can be served. */
export function brandImage(dir: string, which: "mark" | "wordmark"): { body: Buffer; type: string } | null {
  const file = loadBrand(dir)[which];
  if (!file) return null;
  const full = path.join(path.resolve(dir), "brand", file);
  const type = MIME[path.extname(file).toLowerCase()];
  return type && fs.existsSync(full) ? { body: fs.readFileSync(full), type } : null;
}
