/**
 * @studio/api-client — the only way the web app calls the Story Studio API (Constitution I).
 * Paths and types come from src/schema.d.ts (generated); never call the API with untyped fetch.
 */
import createClient, {
  type Client,
  type ClientOptions,
  type Middleware,
} from "openapi-fetch";
import type { components, paths } from "./schema";

export type { components, paths };
export type Schemas = components["schemas"];
export type Health = Schemas["Health"];
export type StudioClient = Client<paths>;

export interface StudioClientOptions {
  /** Origin of the API: "" = same origin in the browser; e.g. http://api:8000 on the server. */
  baseUrl?: string;
  credentials?: RequestCredentials;
  headers?: Record<string, string>;
  fetch?: ClientOptions["fetch"];
  /** Browser clients: returns Django's CSRF token for unsafe requests (used from Slice 001). */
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

export function createStudioClient(
  options: StudioClientOptions = {},
): StudioClient {
  const client = createClient<paths>({
    baseUrl: options.baseUrl ?? "",
    credentials: options.credentials ?? "include",
    headers: options.headers,
    fetch: options.fetch,
  });
  if (options.csrfToken) client.use(csrfMiddleware(options.csrfToken));
  return client;
}
