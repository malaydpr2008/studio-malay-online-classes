import { createStudioClient, type StudioClient } from "@studio/api-client";
import { ApiError, isMfaSetupRequired, isNotAuthenticated, networkError } from "./errors";
import { currentPath, loginPath, mfaSetupPath } from "./redirects";

/**
 * The one API client (docs/guides/03-frontend-playbook.md §3). In the browser it calls the same origin
 * (Caddy routes /api/*); on the server it calls the API container directly (API_INTERNAL_URL).
 */
export function apiBaseUrl(): string {
  if (typeof window !== "undefined") return "";
  return process.env.API_INTERNAL_URL ?? "http://api:8000";
}

/** Django's CSRF cookie (set by GET /_allauth/browser/v1/config, research R4). */
export function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  const match = document.cookie.split("; ").find((c) => c.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.slice(name.length + 1)) : undefined;
}

export function makeApi(baseUrl: string = apiBaseUrl()): StudioClient {
  return createStudioClient({
    baseUrl,
    credentials: "include",
    csrfToken: () => readCookie("csrftoken"),
  });
}

let browserClient: StudioClient | null = null;

/** The browser's client (same origin, session cookie, `X-CSRFToken` on unsafe calls). */
export function api(): StudioClient {
  if (typeof window === "undefined") return makeApi();
  browserClient ??= makeApi("");
  return browserClient;
}

/** Return `data` or throw ApiError with the API's error shape (status 0 = no response). */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result: { data?: T; error?: unknown; response: Response };
  try {
    result = await call;
  } catch {
    throw networkError();
  }
  const { data, error, response } = result;
  if (response.ok && data !== undefined) return data;
  throw new ApiError(response.status, error);
}

/**
 * Where a failed call must send the user (contracts/ui.md §0): 401 → sign in, 403
 * `mfa_setup_required` → two-step setup; both carry the current page as `next`. `null` = stay.
 */
export function apiErrorRedirect(
  error: unknown,
  location: { pathname: string; search: string },
): string | null {
  // already on a sign-in page: never bounce between them
  if (location.pathname.startsWith("/auth/")) return null;
  const next = currentPath(location);
  if (isNotAuthenticated(error)) return loginPath(next);
  if (isMfaSetupRequired(error)) return mfaSetupPath(next);
  return null;
}

/**
 * The one global handler (used by the QueryCache and MutationCache `onError`, lib/query.ts).
 * Returns true when it navigated away.
 */
export function onApiError(
  error: unknown,
  navigate: (url: string) => void,
  location: { pathname: string; search: string } = window.location,
): boolean {
  const target = apiErrorRedirect(error, location);
  if (!target) return false;
  navigate(target);
  return true;
}
