import { describe, expect, it } from "vitest";
import {
  absoluteDate,
  descriptionParagraphs,
  editedLabel,
  relativeTime,
  roleLabel,
  visibleGenres,
} from "@/features/universes/lib/format";

const now = new Date("2027-01-03T12:00:00Z");
const ago = (seconds: number) => new Date(now.getTime() - seconds * 1000).toISOString();

describe("relative dates (contracts/ui.md §0 Dates)", () => {
  it.each([
    [0, "Edited just now"],
    [59, "Edited just now"],
    [60, "Edited 1 minute ago"],
    [5 * 60, "Edited 5 minutes ago"],
    [2 * 3600, "Edited 2 hours ago"],
    [24 * 3600, "Edited yesterday"],
    [3 * 24 * 3600, "Edited 3 days ago"],
    [14 * 24 * 3600, "Edited 2 weeks ago"],
    [400 * 24 * 3600, "Edited last year"],
  ])("%i s ago → %s", (seconds, label) => {
    expect(editedLabel(ago(seconds), now)).toBe(label);
  });

  it("treats small clock skew into the future as just now", () => {
    expect(relativeTime(new Date(now.getTime() + 5000).toISOString(), now)).toBe("just now");
  });
});

describe("absolute dates", () => {
  it("formats en-IN medium in the user's time zone", () => {
    expect(absoluteDate("2027-01-03T12:00:00Z", "Asia/Kolkata")).toBe("3 Jan 2027");
    // 20:00 UTC on 2 Jan is already 3 Jan in Kolkata
    expect(absoluteDate("2027-01-02T20:00:00Z", "Asia/Kolkata")).toBe("3 Jan 2027");
    expect(absoluteDate("2027-01-02T20:00:00Z", "UTC")).toBe("2 Jan 2027");
  });

  it("ignores an unknown time zone instead of failing", () => {
    expect(() => absoluteDate("2027-01-03T12:00:00Z", "Mars/Olympus")).not.toThrow();
  });
});

describe("card helpers", () => {
  it("shows 3 genres then +N", () => {
    expect(visibleGenres(["a", "b", "c", "d", "e"])).toEqual({ shown: ["a", "b", "c"], more: 2 });
    expect(visibleGenres(["a"])).toEqual({ shown: ["a"], more: 0 });
  });

  it("splits the description into paragraphs, Devanagari included", () => {
    expect(descriptionParagraphs("One.\n\nदो।\n\n\nThree\nline")).toEqual([
      "One.",
      "दो।",
      "Three\nline",
    ]);
    expect(descriptionParagraphs("")).toEqual([]);
  });

  it("labels roles", () => {
    expect(roleLabel("owner")).toBe("Owner");
    expect(roleLabel("reader")).toBe("Reader");
  });
});
