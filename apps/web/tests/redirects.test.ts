import { describe, expect, it } from "vitest";
import { currentPath, loginPath, mfaPath, mfaSetupPath, safeNext } from "@/lib/redirects";

// contracts/ui.md §0 Global 401: `next` only when it starts with "/", not "//" and not "/auth/".
describe("safeNext", () => {
  it.each([
    ["/", "/"],
    ["/projects/aryavarta", "/projects/aryavarta"],
    ["/projects/aryavarta?tab=x#top", "/projects/aryavarta?tab=x#top"],
    ["/me", "/me"],
    ["/authors", "/authors"],
  ])("keeps the same-site path %s", (input, expected) => {
    expect(safeNext(input)).toBe(expected);
  });

  it.each([
    [null],
    [undefined],
    [""],
    ["projects"],
    ["https://evil.example/"],
    ["//evil.example/"],
    ["/\\evil.example"],
    ["\\\\evil.example"],
    ["javascript:alert(1)"],
    ["/auth/login"],
    ["/auth/mfa?setup=1"],
    ["/auth"],
    ["/ok\nSet-Cookie: x"],
  ])("falls back to / for %j", (input) => {
    expect(safeNext(input)).toBe("/");
  });

  it("uses the given fallback", () => {
    expect(safeNext("//x", "/me")).toBe("/me");
  });
});

describe("sign-in URLs", () => {
  it("carry an encoded next", () => {
    expect(loginPath("/projects/aryavarta?x=1")).toBe(
      "/auth/login?next=%2Fprojects%2Faryavarta%3Fx%3D1",
    );
    expect(mfaPath("/me")).toBe("/auth/mfa?next=%2Fme");
    expect(mfaSetupPath("/me")).toBe("/auth/mfa?setup=1&next=%2Fme");
  });

  it("drop next when it is / or unsafe", () => {
    expect(loginPath("/")).toBe("/auth/login");
    expect(loginPath("//evil.example")).toBe("/auth/login");
    expect(mfaSetupPath(null)).toBe("/auth/mfa?setup=1");
  });

  it("build next from a location", () => {
    expect(currentPath({ pathname: "/projects/a", search: "?q=1" })).toBe("/projects/a?q=1");
  });
});
