import { createStudioClient, type StudioClient } from "@studio/api-client";
import { ApiError } from "./errors";

/**
 * The one API client (docs/guides/03-frontend-playbook.md §3). In the browser it calls the same origin
 * (Caddy routes /api/*); on the server it calls the API container directly (API_INTERNAL_URL).
 */
export function apiBaseUrl(): string {
  if (typeof window !== "undefined") return "";
  return process.env.API_INTERNAL_URL ?? "http://api:8000";
}

export function makeApi(baseUrl: string = apiBaseUrl()): StudioClient {
  return createStudioClient({ baseUrl, credentials: "include" });
}

/** Return `data` or throw ApiError with the API's error shape. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await call;
  if (response.ok && data !== undefined) return data;
  throw new ApiError(response.status, error);
}
