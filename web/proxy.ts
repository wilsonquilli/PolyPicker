import { NextResponse, type NextRequest } from "next/server";

type Lang = "en" | "es";
export const LANG_COOKIE = "pp-lang";
const YEAR = 60 * 60 * 24 * 365;

function fromHeader(header: string | null): Lang {
  for (const part of (header ?? "").split(",")) {
    const code = part.trim().slice(0, 2).toLowerCase();
    if (code === "es" || code === "en") return code;
  }
  return "en";
}

// Also in next.config.ts headers(), but on Vercel a page answered through this proxy (rewrite/redirect, often from
// the edge cache) doesn't reliably get those, so set them here on every page response too.
const SECURITY_HEADERS: Record<string, string> = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "strict-origin-when-cross-origin",
};

function secure(res: NextResponse): NextResponse {
  for (const [k, v] of Object.entries(SECURITY_HEADERS)) res.headers.set(k, v);
  return res;
}

export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const prefix = pathname.match(/^\/(en|es)(?=\/|$)/);
  if (prefix) {
    const res = NextResponse.redirect(new URL((pathname.slice(3) || "/") + search, request.url));
    res.cookies.set(LANG_COOKIE, prefix[1], { path: "/", maxAge: YEAR, sameSite: "lax" });
    return secure(res);
  }
  const saved = request.cookies.get(LANG_COOKIE)?.value;
  const lang: Lang = saved === "es" || saved === "en" ? saved : fromHeader(request.headers.get("accept-language"));
  const res = NextResponse.rewrite(new URL(`/${lang}${pathname === "/" ? "" : pathname}${search}`, request.url));
  res.headers.set("Vary", "Cookie, Accept-Language"); // same URL, two languages: shared caches must key on these
  return secure(res);
}

export const config = {
  matcher: ["/((?!_next/|api/|.*\\.[a-zA-Z0-9]+$).*)"],
};
