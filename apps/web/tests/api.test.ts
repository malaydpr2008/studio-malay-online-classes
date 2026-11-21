import { describe, expect, it } from "vitest";
import { unwrap } from "@/lib/api";
import { ApiError } from "@/lib/errors";

function result<T>(status: number, data?: T, error?: unknown) {
  return Promise.resolve({
    data,
    error,
    response: new Response(null, { status }),
  });
}

describe("unwrap", () => {
  it("returns data on success", async () => {
    await expect(unwrap(result(200, { status: "ok" }))).resolves.toEqual({
      status: "ok",
    });
  });

  it("throws ApiError with the API's error shape (docs/13-api.md §5)", async () => {
    const body = {
      type: "domain_error",
      code: "tree_cycle",
      detail: "A place can't be inside itself.",
      fields: {},
    };
    const error = await unwrap(result(422, undefined, body)).catch(
      (e: unknown) => e,
    );
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 422,
      type: "domain_error",
      code: "tree_cycle",
      message: body.detail,
    });
  });

  it("keeps the current object of a revision conflict", async () => {
    const body = {
      type: "revision_conflict",
      code: "revision_conflict",
      detail: "Changed elsewhere.",
      current: { revision: 7 },
    };
    const error = (await unwrap(result(409, undefined, body)).catch(
      (e: unknown) => e,
    )) as ApiError;
    expect(error.current).toEqual({ revision: 7 });
  });

  it("falls back to a type from the status when the body has none", async () => {
    const error = (await unwrap(result(404, undefined, "Not Found")).catch(
      (e: unknown) => e,
    )) as ApiError;
    expect(error.type).toBe("not_found");
    expect(error.message).toBe("Request failed (404)");
  });
});
