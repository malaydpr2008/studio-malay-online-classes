/**
 * Browser-side sign-in calls over allauth headless (research R2, R4; contracts/api.md §5).
 * Only the auth pages and the account menu import this. allauth answers with its own shape
 * `{status, data, meta, errors:[{code, message, param}]}`, normalised here to `AuthResult`.
 */
import { createAuthClient, type AuthClient } from "@studio/api-client";
import { readCookie } from "./api";
import { ApiError, networkError } from "./errors";

export type AuthError = { code: string; message: string; param?: string };
export type AuthFlow = { id: string; is_pending?: boolean; types?: string[] };
export type AuthMethod = { method: string; at: number; reauthenticated?: boolean };

export type AuthResult = {
  /** HTTP status; 0 = no response (network failure) */
  status: number;
  isAuthenticated: boolean;
  /** signed in (also while a re-authentication is asked for) */
  hasUser: boolean;
  flows: AuthFlow[];
  /** id of the flow the user must finish next, e.g. "mfa_authenticate" */
  pendingFlow: string | null;
  methods: AuthMethod[];
  errors: AuthError[];
  data: unknown;
  meta: Record<string, unknown>;
  /** server time of the answer in seconds (HTTP Date header), else the browser's clock */
  serverTime: number;
};

const BASE = "/_allauth/browser/v1" as const;

let client: AuthClient | null = null;
function auth(): AuthClient {
  client ??= createAuthClient({ csrfToken: () => readCookie("csrftoken") });
  return client;
}

/** Pure: allauth's body → AuthResult. Exported for unit tests. */
export function toAuthResult(
  status: number,
  body: unknown,
  dateHeader?: string | null,
): AuthResult {
  const b = (typeof body === "object" && body !== null ? body : {}) as {
    data?: { user?: unknown; flows?: AuthFlow[]; methods?: AuthMethod[] };
    meta?: Record<string, unknown>;
    errors?: AuthError[];
  };
  const flows = Array.isArray(b.data?.flows) ? b.data.flows : [];
  const parsedDate = dateHeader ? Date.parse(dateHeader) : NaN;
  return {
    status,
    isAuthenticated: b.meta?.is_authenticated === true,
    hasUser: b.data?.user != null,
    flows,
    pendingFlow: flows.find((f) => f.is_pending)?.id ?? null,
    methods: Array.isArray(b.data?.methods) ? b.data.methods : [],
    errors: Array.isArray(b.errors) ? b.errors : [],
    data: b.data,
    meta: b.meta ?? {},
    serverTime: (Number.isNaN(parsedDate) ? Date.now() : parsedDate) / 1000,
  };
}

const NETWORK: AuthResult = toAuthResult(0, { errors: [{ code: "network", message: "" }] });

async function call(
  promise: Promise<{ response: Response; data?: unknown; error?: unknown }>,
): Promise<AuthResult> {
  try {
    const { response, data, error } = await promise;
    return toAuthResult(response.status, data ?? error, response.headers.get("date"));
  } catch {
    return { ...NETWORK, serverTime: Date.now() / 1000 };
  }
}

export type AuthConfig = {
  isOpenForSignup: boolean;
  providers: { id: string; name: string }[];
};

/** Sets the `csrftoken` cookie (research R4) and returns the server's auth configuration. */
export async function getConfig(): Promise<AuthConfig | null> {
  try {
    const { data } = await auth().GET(`${BASE}/config`);
    const d = data?.data;
    if (!d) return null;
    return {
      isOpenForSignup: d.account.is_open_for_signup === true,
      providers: (d.socialaccount?.providers ?? []).map((p) => ({ id: p.id, name: p.name })),
    };
  } catch {
    return null;
  }
}

/** Makes sure the CSRF cookie exists before an unsafe call. */
async function ensureCsrf(): Promise<void> {
  if (!readCookie("csrftoken")) await getConfig();
}

export const getSession = () => call(auth().GET(`${BASE}/auth/session`));

export async function signIn(email: string, password: string) {
  await ensureCsrf();
  return call(auth().POST(`${BASE}/auth/login`, { body: { email, password } }));
}

export async function signOut() {
  await ensureCsrf();
  return call(auth().DELETE(`${BASE}/auth/session`));
}

/** The 6-digit code (or a recovery code) after the password. */
export async function authenticate2fa(code: string) {
  await ensureCsrf();
  return call(auth().POST(`${BASE}/auth/2fa/authenticate`, { body: { code } }));
}

/** Step 0 of the setup (contracts/ui.md §2b): password again, valid 5 minutes. */
export async function reauthenticate(password: string) {
  await ensureCsrf();
  return call(auth().POST(`${BASE}/auth/reauthenticate`, { body: { password } }));
}

/** A new TOTP secret + otpauth:// URL (allauth answers 404 "not set up yet" with them in `meta`). */
export async function startTotpSetup(): Promise<
  | { kind: "secret"; secret: string; url: string }
  | { kind: "active" }
  | { kind: "error"; result: AuthResult }
> {
  const result = await call(auth().GET(`${BASE}/account/authenticators/totp`));
  const secret = result.meta.secret;
  const url = result.meta.totp_url;
  if (result.status === 404 && typeof secret === "string" && typeof url === "string")
    return { kind: "secret", secret, url };
  if (result.status === 200) return { kind: "active" };
  return { kind: "error", result };
}

export async function activateTotp(code: string) {
  await ensureCsrf();
  return call(auth().POST(`${BASE}/account/authenticators/totp`, { body: { code } }));
}

/** Unused recovery codes (`codes` null unless 200). */
export async function getRecoveryCodes(): Promise<{ codes: string[] | null; result: AuthResult }> {
  const result = await call(auth().GET(`${BASE}/account/authenticators/recovery-codes`));
  const data = result.data as { unused_codes?: unknown } | undefined;
  const codes =
    result.status === 200 && Array.isArray(data?.unused_codes)
      ? data.unused_codes.filter((c): c is string => typeof c === "string")
      : null;
  return { codes, result };
}

/** Recovery-code counts from GET …/account/authenticators (no re-authentication needed). */
export async function getRecoveryCodeCount(): Promise<{
  unused: number;
  total: number;
} | null> {
  const result = await call(auth().GET(`${BASE}/account/authenticators`));
  if (result.status !== 200 || !Array.isArray(result.data)) return null;
  const entry = (
    result.data as { type?: string; unused_code_count?: number; total_code_count?: number }[]
  ).find((a) => a.type === "recovery_codes");
  if (!entry) return { unused: 0, total: 0 };
  return { unused: entry.unused_code_count ?? 0, total: entry.total_code_count ?? 0 };
}

/** A fresh set of recovery codes (the old ones stop working); needs a recent re-authentication. */
export async function regenerateRecoveryCodes(): Promise<AuthResult> {
  await ensureCsrf();
  return call(auth().POST(`${BASE}/account/authenticators/recovery-codes`));
}

/** Re-authentication with the authenticator code (before showing or making recovery codes). */
export async function reauthenticate2fa(code: string) {
  await ensureCsrf();
  return call(auth().POST(`${BASE}/auth/2fa/reauthenticate`, { body: { code } }));
}

export type ProviderAccount = { provider: string; uid: string; display: string };

/** Connected social accounts (GET …/account/providers). `null` on failure. */
export async function getProviderAccounts(): Promise<ProviderAccount[] | null> {
  const result = await call(auth().GET(`${BASE}/account/providers`));
  if (result.status !== 200 || !Array.isArray(result.data)) return null;
  return (result.data as { provider?: { id?: string }; uid?: string; display?: string }[]).map(
    (a) => ({ provider: a.provider?.id ?? "", uid: a.uid ?? "", display: a.display ?? "" }),
  );
}

export async function disconnectProvider(provider: string, account: string) {
  await ensureCsrf();
  return call(auth().DELETE(`${BASE}/account/providers`, { body: { provider, account } }));
}

export async function requestPasswordReset(email: string) {
  await ensureCsrf();
  return call(auth().POST(`${BASE}/auth/password/request`, { body: { email } }));
}

/** Checks a reset link's key on page load (200 = valid). */
export function checkResetKey(key: string) {
  return call(
    auth().GET(`${BASE}/auth/password/reset`, {
      params: { header: { "X-Password-Reset-Key": key } },
    }),
  );
}

export async function resetPassword(key: string, password: string) {
  await ensureCsrf();
  return call(auth().POST(`${BASE}/auth/password/reset`, { body: { key, password } }));
}

// ── helpers on results ────────────────────────────────────────────────────────────────────

export function isRateLimited(result: AuthResult): boolean {
  return result.status === 429 || result.errors.some((e) => e.code === "too_many_login_attempts");
}

export function isNetworkFailure(result: AuthResult): boolean {
  return result.status === 0;
}

/** allauth asks for the password again before a security change (401 while signed in). */
export function needsReauthentication(result: AuthResult): boolean {
  return result.status === 401 && result.flows.some((f) => f.id === "reauthenticate");
}

/**
 * Pure: an allauth failure as an error for `ErrorState` (its message is what the user sees): no
 * response → the network copy; 429 → "Too many attempts"; else allauth's own message.
 */
export function authFailure(result: AuthResult): ApiError {
  if (isNetworkFailure(result)) return networkError();
  if (isRateLimited(result))
    return new ApiError(429, {
      type: "rate_limited",
      detail: "Too many attempts. Try again later.",
    });
  return new ApiError(result.status, {
    detail: result.errors[0]?.message || "Something went wrong. Try again.",
  });
}

/** Pure: which re-authentication a 401 asks for: the authenticator code if offered, else password. */
export function reauthKind(result: AuthResult): "code" | "password" | null {
  if (result.status !== 401) return null;
  if (result.flows.some((f) => f.id === "mfa_reauthenticate")) return "code";
  if (result.flows.some((f) => f.id === "reauthenticate")) return "password";
  return null;
}

/** How long a re-authentication counts (allauth ACCOUNT_REAUTHENTICATION_TIMEOUT, 300 s). */
export const REAUTH_SECONDS = 300;
/** Ask again a little early, so setup never fails half-way because of the time limit. */
const REAUTH_MARGIN_SECONDS = 30;

/**
 * Pure: did this session confirm the password recently enough for the TOTP setup?
 * Uses the `methods` list of GET …/auth/session (entries with `reauthenticated: true`).
 */
export function recentlyReauthenticated(session: AuthResult): boolean {
  const last = [...session.methods].reverse().find((m) => m.reauthenticated);
  if (!last) return false;
  return session.serverTime - last.at < REAUTH_SECONDS - REAUTH_MARGIN_SECONDS;
}

/** Text form for the "Continue with Google" redirect (allauth provider redirect, form POST). */
export const PROVIDER_REDIRECT_URL = `${BASE}/auth/provider/redirect`;
