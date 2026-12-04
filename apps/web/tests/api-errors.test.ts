import { QueryClient } from "@tanstack/react-query";
import { describe, expect, it, vi } from "vitest";
import { apiErrorRedirect, onApiError, unwrap } from "@/lib/api";
import { ApiError, fieldError, isMfaSetupRequired, isNotAuthenticated } from "@/lib/errors";
import { makeQueryClient, shouldRetry } from "@/lib/query";

const at = (pathname: string, search = "") => ({ pathname, search });
const notAuthenticated = new ApiError(401, {
  type: "not_authenticated",
  code: "not_authenticated",
  detail: "Authentication credentials were not provided.",
});
const mfaRequired = new ApiError(403, {
  type: "permission_denied",
  code: "mfa_setup_required",
  detail: "Set up two-step sign-in first.",
});
const forbidden = new ApiError(403, { type: "permission_denied", code: "permission_denied" });

// contracts/ui.md §0 Global 401 / Global 403 `mfa_setup_required`
describe("apiErrorRedirect", () => {
  it("sends 401 to sign in with the current page as next", () => {
    expect(apiErrorRedirect(notAuthenticated, at("/projects/aryavarta", "?v=1"))).toBe(
      "/auth/login?next=%2Fprojects%2Faryavarta%3Fv%3D1",
    );
  });

  it("sends 403 mfa_setup_required to the setup", () => {
    expect(apiErrorRedirect(mfaRequired, at("/"))).toBe("/auth/mfa?setup=1");
    expect(apiErrorRedirect(mfaRequired, at("/me"))).toBe("/auth/mfa?setup=1&next=%2Fme");
  });

  it("leaves other errors to the screen", () => {
    expect(apiErrorRedirect(forbidden, at("/"))).toBeNull();
    expect(apiErrorRedirect(new ApiError(404, {}), at("/"))).toBeNull();
    expect(apiErrorRedirect(new TypeError("x"), at("/"))).toBeNull();
  });

  it("never redirects from a sign-in page", () => {
    expect(apiErrorRedirect(notAuthenticated, at("/auth/mfa", "?setup=1"))).toBeNull();
  });
});

describe("onApiError", () => {
  it("navigates once and reports it", () => {
    const navigate = vi.fn();
    expect(onApiError(notAuthenticated, navigate, at("/me"))).toBe(true);
    expect(navigate).toHaveBeenCalledWith("/auth/login?next=%2Fme");
    expect(onApiError(forbidden, navigate, at("/me"))).toBe(false);
    expect(navigate).toHaveBeenCalledOnce();
  });
});

describe("makeQueryClient", () => {
  it("routes query and mutation failures through the one handler", async () => {
    const navigate = vi.fn();
    const client: QueryClient = makeQueryClient(navigate);
    window.history.replaceState(null, "", "/projects/aryavarta");
    await client
      .fetchQuery({ queryKey: ["x"], queryFn: () => Promise.reject(mfaRequired), retry: false })
      .catch(() => {});
    expect(navigate).toHaveBeenCalledWith("/auth/mfa?setup=1&next=%2Fprojects%2Faryavarta");
    const mutation = client.getMutationCache().build(client, {
      mutationFn: () => Promise.reject(notAuthenticated),
    });
    await mutation.execute(undefined).catch(() => {});
    expect(navigate).toHaveBeenLastCalledWith("/auth/login?next=%2Fprojects%2Faryavarta");
    window.history.replaceState(null, "", "/");
  });

  it("never retries client errors", () => {
    expect(shouldRetry(0, notAuthenticated)).toBe(false);
    expect(shouldRetry(0, new ApiError(500, {}))).toBe(true);
    expect(shouldRetry(1, new ApiError(500, {}))).toBe(false);
  });
});

describe("error helpers", () => {
  it("recognise 401 and mfa_setup_required", () => {
    expect(isNotAuthenticated(notAuthenticated)).toBe(true);
    expect(isMfaSetupRequired(mfaRequired)).toBe(true);
    expect(isMfaSetupRequired(forbidden)).toBe(false);
  });

  it("read the first field message", () => {
    const e = new ApiError(400, { fields: { title: ["Enter a title.", "Other"] } });
    expect(fieldError(e, "title")).toBe("Enter a title.");
    expect(fieldError(e, "slug")).toBeUndefined();
  });

  it("unwrap turns a failed fetch into a network error", async () => {
    const error = (await unwrap(Promise.reject(new TypeError("Failed to fetch"))).catch(
      (e: unknown) => e,
    )) as ApiError;
    expect(error).toBeInstanceOf(ApiError);
    expect(error.type).toBe("network_error");
    expect(error.status).toBe(0);
  });
});
