import { webcrypto } from "node:crypto";
import { describe, expect, it } from "vitest";
import { newId } from "@/lib/ids";

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

describe("newId", () => {
  it("uses randomUUID when the page is a secure context", () => {
    expect(
      newId({
        randomUUID: () => "from-random-uuid",
        getRandomValues: <T extends ArrayBufferView | null>(a: T) => a,
      }),
    ).toBe("from-random-uuid");
  });
  it("falls back to getRandomValues over plain HTTP (no randomUUID)", () => {
    const insecure = { getRandomValues: webcrypto.getRandomValues.bind(webcrypto) };
    const ids = new Set(Array.from({ length: 50 }, () => newId(insecure)));
    expect(ids.size).toBe(50);
    for (const id of ids) expect(id).toMatch(UUID_V4);
  });
});
