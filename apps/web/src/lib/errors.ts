// One error shape for every API failure (docs/13-api.md §5).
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
    const data = (
      typeof body === "object" && body !== null ? body : {}
    ) as Record<string, unknown>;
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : `Request failed (${status})`;
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.type = (
      typeof data.type === "string" ? data.type : defaultType(status)
    ) as ApiErrorType;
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
