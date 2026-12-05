// One error shape for every API failure (docs/13-api.md §5; contracts/api.md §1).
export type ApiErrorType =
  | "validation_error"
  | "domain_error"
  | "not_found"
  | "permission_denied"
  | "not_authenticated"
  | "revision_conflict"
  | "rate_limited"
  | "server_error"
  | "network_error";

export class ApiError extends Error {
  readonly status: number;
  readonly type: ApiErrorType;
  readonly code: string;
  readonly fields: Record<string, string[]>;
  readonly current: unknown;

  constructor(status: number, body: unknown) {
    const data = (typeof body === "object" && body !== null ? body : {}) as Record<string, unknown>;
    const detail = typeof data.detail === "string" ? data.detail : `Request failed (${status})`;
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.type = (typeof data.type === "string" ? data.type : defaultType(status)) as ApiErrorType;
    this.code = typeof data.code === "string" ? data.code : this.type;
    this.fields = (data.fields as Record<string, string[]> | undefined) ?? {};
    this.current = data.current;
  }
}

function defaultType(status: number): ApiErrorType {
  if (status === 0) return "network_error";
  if (status === 400) return "validation_error";
  if (status === 401) return "not_authenticated";
  if (status === 403) return "permission_denied";
  if (status === 404) return "not_found";
  if (status === 409) return "revision_conflict";
  if (status === 429) return "rate_limited";
  return "server_error";
}

/** No response at all (fetch rejected): status 0, type `network_error`. */
export function networkError(): ApiError {
  return new ApiError(0, { type: "network_error", code: "network_error" });
}

/** 401: no session, or only half signed in (two-step code still pending). */
export function isNotAuthenticated(error: unknown): error is ApiError {
  return error instanceof ApiError && error.status === 401;
}

/** 403 `mfa_setup_required`: signed in, but two-step sign-in is not set up yet (Clarification Q1). */
export function isMfaSetupRequired(error: unknown): error is ApiError {
  return error instanceof ApiError && error.status === 403 && error.code === "mfa_setup_required";
}

/** First server message for a form field (contracts/ui.md §0 Forms), if any. */
export function fieldError(error: unknown, name: string): string | undefined {
  if (!(error instanceof ApiError)) return undefined;
  return error.fields[name]?.[0];
}
