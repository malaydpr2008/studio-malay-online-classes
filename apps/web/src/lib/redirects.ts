/**
 * Where to send the user after sign-in, and the sign-in / setup URLs that carry it
 * (specs/001-accounts-universe-workspace/contracts/ui.md §0 "Global 401", "Global 403").
 * Pure functions: unit-tested in tests/redirects.test.ts.
 */

/**
 * `next` is used only when it is a same-site path: starts with "/", not "//" (another host),
 * no backslash (browsers read "/\\host" as "//host"), no control characters, and not an
 * "/auth/…" page (no loops). Anything else → "/".
 */
export function safeNext(next: string | null | undefined, fallback = "/"): string {
  if (!next || !next.startsWith("/") || next.startsWith("//")) return fallback;
  if (next.includes("\\") || /[\u0000-\u001f\u007f]/.test(next)) return fallback;
  let url: URL;
  try {
    url = new URL(next, "http://same.origin");
  } catch {
    return fallback;
  }
  if (url.origin !== "http://same.origin") return fallback;
  if (url.pathname === "/auth" || url.pathname.startsWith("/auth/")) return fallback;
  return url.pathname + url.search + url.hash;
}

/** The current page as a `next` value. */
export function currentPath(location: { pathname: string; search: string }): string {
  return location.pathname + location.search;
}

function withNext(base: string, next: string | null | undefined): string {
  const target = safeNext(next, "");
  if (!target || target === "/") return base;
  return `${base}${base.includes("?") ? "&" : "?"}next=${encodeURIComponent(target)}`;
}

/** `/auth/login?next=…` (no `next` when it would be "/"). */
export function loginPath(next?: string | null): string {
  return withNext("/auth/login", next);
}

/** `/auth/mfa?next=…`: the code step after the password. */
export function mfaPath(next?: string | null): string {
  return withNext("/auth/mfa", next);
}

/** `/auth/mfa?setup=1&next=…`: required first-time setup (Clarification Q1). */
export function mfaSetupPath(next?: string | null): string {
  return withNext("/auth/mfa?setup=1", next);
}
