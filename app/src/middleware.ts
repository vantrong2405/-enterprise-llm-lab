import { NextResponse, type NextRequest } from "next/server";

/** Optional login for self-hosting (risk R-10): when BASIC_AUTH="user:password" is set, every page and API needs it (HTTP basic auth).
 * Unset = open, as on a laptop. Use it over HTTPS (tunnel or reverse proxy), otherwise the password travels in clear text. */
const same = (a: string, b: string) => {
  let d = a.length ^ b.length;
  for (let i = 0; i < Math.max(a.length, b.length); i++) d |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0); // no early exit
  return d === 0;
};

export function middleware(req: NextRequest) {
  const want = process.env.BASIC_AUTH;
  if (!want) return NextResponse.next();
  const h = req.headers.get("authorization") ?? "";
  if (h.startsWith("Basic ")) {
    try {
      const given = new TextDecoder().decode(Uint8Array.from(atob(h.slice(6)), (c) => c.charCodeAt(0)));
      if (same(given, want)) return NextResponse.next();
    } catch { /* malformed header: fall through to 401 */ }
  }
  return new NextResponse("Cần đăng nhập để dùng trợ lý.", { status: 401, headers: { "WWW-Authenticate": 'Basic realm="Tro ly hoi dap", charset="UTF-8"' } });
}

export const config = { matcher: ["/((?!_next/static|_next/image).*)"] };
