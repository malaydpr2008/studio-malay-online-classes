import { describe, expect, it } from "vitest";
import {
  checkFontSize,
  checkLineHeight,
  filterTimeZones,
  FONT_SIZE_HINT,
  LINE_HEIGHT_HINT,
  meFieldError,
  recoveryCountText,
  timeZoneList,
} from "@/features/me/lib/prefs";
import { reauthKind, toAuthResult } from "@/lib/auth";

describe("checkFontSize", () => {
  it("accepts whole numbers from 14 to 28", () => {
    expect(checkFontSize("14")).toEqual({ value: 14 });
    expect(checkFontSize(" 28 ")).toEqual({ value: 28 });
  });
  it("refuses out of range, fractions and text", () => {
    for (const raw of ["13", "29", "40", "18.5", "", "abc"])
      expect(checkFontSize(raw)).toEqual({ error: FONT_SIZE_HINT });
  });
});

describe("checkLineHeight", () => {
  it("accepts 1.5 to 2.2 and rounds to two decimals", () => {
    expect(checkLineHeight("1.5")).toEqual({ value: 1.5 });
    expect(checkLineHeight("2.2")).toEqual({ value: 2.2 });
    expect(checkLineHeight("1.8000001")).toEqual({ value: 1.8 });
  });
  it("refuses out of range and text", () => {
    for (const raw of ["1.4", "2.3", "", "x"])
      expect(checkLineHeight(raw)).toEqual({ error: LINE_HEIGHT_HINT });
  });
});

describe("timeZoneList", () => {
  it("keeps a saved zone the browser does not list, adds UTC, sorts", () => {
    expect(timeZoneList(["Europe/Berlin", "Asia/Kolkata"], "Etc/GMT+5")).toEqual([
      "Asia/Kolkata",
      "Etc/GMT+5",
      "Europe/Berlin",
      "UTC",
    ]);
  });
  it("does not duplicate", () => {
    expect(timeZoneList(["UTC", "Asia/Kolkata"], "Asia/Kolkata")).toEqual(["Asia/Kolkata", "UTC"]);
  });
});

describe("recoveryCountText", () => {
  it("counts and warns at two or fewer", () => {
    expect(recoveryCountText(10, 10)).toEqual({
      text: "10 of 10 recovery codes left.",
      warn: false,
    });
    expect(recoveryCountText(2, 10)).toEqual({ text: "2 of 10 recovery codes left.", warn: true });
  });
});

describe("meFieldError", () => {
  it("reads dotted keys, then the parent key", () => {
    expect(meFieldError({ "editor_prefs.font_size": ["Too big."] }, "editor_prefs.font_size")).toBe(
      "Too big.",
    );
    expect(meFieldError({ editor_prefs: ["Unknown key."] }, "editor_prefs.font")).toBe(
      "Unknown key.",
    );
    expect(meFieldError({}, "timezone")).toBeUndefined();
  });
});

describe("reauthKind", () => {
  it("prefers the authenticator code when offered", () => {
    const body = { data: { flows: [{ id: "reauthenticate" }, { id: "mfa_reauthenticate" }] } };
    expect(reauthKind(toAuthResult(401, body))).toBe("code");
  });
  it("falls back to the password", () => {
    expect(reauthKind(toAuthResult(401, { data: { flows: [{ id: "reauthenticate" }] } }))).toBe(
      "password",
    );
  });
  it("is null when nothing is asked", () => {
    expect(reauthKind(toAuthResult(200, {}))).toBeNull();
    expect(reauthKind(toAuthResult(401, { data: { flows: [] } }))).toBeNull();
  });
});

describe("filterTimeZones", () => {
  const zones = ["America/New_York", "Asia/Kolkata", "Europe/Berlin"];
  it("matches words in any case, underscores as spaces", () => {
    expect(filterTimeZones(zones, "kolk")).toEqual(["Asia/Kolkata"]);
    expect(filterTimeZones(zones, "new york")).toEqual(["America/New_York"]);
    expect(filterTimeZones(zones, "  ")).toEqual(zones);
  });
  it("finds nothing for an unknown zone", () => {
    expect(filterTimeZones(zones, "Mars/Olympus")).toEqual([]);
  });
});

describe("authFailure", () => {
  it("maps no response, rate limits and allauth messages", async () => {
    const { authFailure } = await import("@/lib/auth");
    const { errorMessage } = await import("@/components/ui/ErrorState");
    expect(errorMessage(authFailure(toAuthResult(0, {})))).toMatch(/Could not reach the server/);
    expect(errorMessage(authFailure(toAuthResult(429, {})))).toBe(
      "Too many attempts. Try again later.",
    );
    expect(
      errorMessage(authFailure(toAuthResult(400, { errors: [{ code: "x", message: "Nope." }] }))),
    ).toBe("Nope.");
    expect(errorMessage(authFailure(toAuthResult(500, {})))).toBe(
      "Something went wrong. Try again.",
    );
  });
});
