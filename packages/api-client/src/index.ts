/**
 * @studio/api-client — the only way the web app calls the Story Studio API (Constitution I).
 * Paths and types come from generated files; never call the API with untyped fetch.
 *   createStudioClient() — our DRF API (src/schema.d.ts, from schema.yml)
 *   createAuthClient()   — allauth headless, browser client (src/auth.d.ts, from auth.json; research R2)
 */
import createClient, { type Client, type ClientOptions, type Middleware } from "openapi-fetch";
import type { components as authComponents, paths as authPaths } from "./auth";
import type { components, paths } from "./schema";

export type { authComponents, authPaths, components, paths };
export type Schemas = components["schemas"];
export type AuthSchemas = authComponents["schemas"];
export type Health = Schemas["Health"];
export type Me = Schemas["Me"];
export type StudioClient = Client<paths>;
export type AuthClient = Client<authPaths>;

export interface StudioClientOptions {
  /** Origin of the API: "" = same origin in the browser; e.g. http://api:8000 on the server. */
  baseUrl?: string;
  credentials?: RequestCredentials;
  headers?: Record<string, string>;
  fetch?: ClientOptions["fetch"];
  /** Browser clients: returns Django's CSRF token (`csrftoken` cookie) for unsafe requests. */
  csrfToken?: () => string | undefined;
}

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

export function csrfMiddleware(getToken: () => string | undefined): Middleware {
  return {
    onRequest({ request }) {
      if (!SAFE_METHODS.has(request.method)) {
        const token = getToken();
        if (token) request.headers.set("X-CSRFToken", token);
      }
      return request;
    },
  };
}

export function createStudioClient(options: StudioClientOptions = {}): StudioClient {
  const client = createClient<paths>({
    baseUrl: options.baseUrl ?? "",
    credentials: options.credentials ?? "include",
    headers: options.headers,
    fetch: options.fetch,
  });
  if (options.csrfToken) client.use(csrfMiddleware(options.csrfToken));
  return client;
}

/**
 * allauth headless, client "browser" (session cookie + CSRF), paths `/_allauth/browser/v1/…`.
 * Responses keep allauth's own shape `{status, data, meta, errors}` (research R2 note).
 */
export function createAuthClient(options: StudioClientOptions = {}): AuthClient {
  const client = createClient<authPaths>({
    baseUrl: options.baseUrl ?? "",
    credentials: options.credentials ?? "include",
    headers: options.headers,
    fetch: options.fetch,
  });
  if (options.csrfToken) client.use(csrfMiddleware(options.csrfToken));
  return client;
}
