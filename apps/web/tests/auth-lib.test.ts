import { describe, expect, it } from "vitest";
import {
  isRateLimited,
  needsReauthentication,
  recentlyReauthenticated,
  toAuthResult,
} from "@/lib/auth";
import { cleanCode, groupKey, recoveryCodesText } from "@/features/auth/lib/format";

// Shapes as answered by allauth 65.23 in the dev stack (contracts/api.md §5).
describe("toAuthResult", () => {
  it("finds the pending two-step flow after the password", () => {
    const r = toAuthResult(401, {
      status: 401,
      data: {
        flows: [{ id: "login" }, { id: "mfa_authenticate", is_pending: true, types: ["totp"] }],
      },
      meta: { is_authenticated: false },
    });
    expect(r.pendingFlow).toBe("mfa_authenticate");
    expect(r.isAuthenticated).toBe(false);
  });

  it("reads errors and the server date", () => {
    const r = toAuthResult(
      400,
      {
        status: 400,
        errors: [{ code: "incorrect_code", message: "Incorrect code.", param: "code" }],
      },
      "Fri, 04 Dec 2026 14:38:47 GMT",
    );
    expect(r.errors[0]?.code).toBe("incorrect_code");
    expect(r.serverTime).toBe(Date.parse("2026-12-04T14:38:47Z") / 1000);
  });
});

describe("re-authentication (contracts/ui.md §2b Step 0)", () => {
  const signedIn = (methods: unknown[], date: string) =>
    toAuthResult(
      200,
      { data: { user: { id: "u" }, methods }, meta: { is_authenticated: true } },
      date,
    );
  const now = Date.parse("2026-12-04T14:00:00Z") / 1000;
  const date = new Date(now * 1000).toUTCString();

  it("is needed right after a password sign-in", () => {
    expect(recentlyReauthenticated(signedIn([{ method: "password", at: now - 2 }], date))).toBe(
      false,
    );
  });

  it("is not needed within the time limit (with a margin)", () => {
    const methods = [
      { method: "password", at: now - 100 },
      { method: "password", at: now - 60, reauthenticated: true },
    ];
    expect(recentlyReauthenticated(signedIn(methods, date))).toBe(true);
    const old = [{ method: "password", at: now - 280, reauthenticated: true }];
    expect(recentlyReauthenticated(signedIn(old, date))).toBe(false);
  });

  it("is recognised on a 401 that lists the reauthenticate flow", () => {
    const r = toAuthResult(401, {
      data: {
        user: { id: "u" },
        flows: [{ id: "reauthenticate" }, { id: "reauthenticate_by_code" }],
      },
      meta: { is_authenticated: true },
    });
    expect(needsReauthentication(r)).toBe(true);
    expect(needsReauthentication(toAuthResult(401, { data: { flows: [{ id: "login" }] } }))).toBe(
      false,
    );
  });
});

describe("rate limits", () => {
  it("are HTTP 429", () => {
    expect(isRateLimited(toAuthResult(429, { status: 429 }))).toBe(true);
    expect(isRateLimited(toAuthResult(400, { errors: [] }))).toBe(false);
  });
});

describe("format helpers", () => {
  it("groups the key by 4", () => {
    expect(groupKey("QSENM6HNV6QZKJPIUIYZHZPRG2TQKKJZ")).toBe(
      "QSEN M6HN V6QZ KJPI UIYZ HZPR G2TQ KKJZ",
    );
    expect(groupKey("ABCDEF")).toBe("ABCD EF");
  });

  it("strips spaces from codes", () => {
    expect(cleanCode(" 123 456 ")).toBe("123456");
  });

  it("writes one recovery code per line", () => {
    expect(recoveryCodesText(["a1", "b2"])).toBe("a1\nb2\n");
  });
});
