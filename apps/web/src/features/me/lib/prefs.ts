// Pure helpers for /me (contracts/ui.md §5); unit-tested in tests/me-prefs.test.ts.

export const FONTS = [
  {
    value: "literata",
    label: "Literata",
    stack: '"Literata", "Noto Serif Devanagari", Georgia, serif',
  },
  {
    value: "source_serif",
    label: "Source Serif 4",
    stack: '"Source Serif 4", "Noto Serif Devanagari", Georgia, serif',
  },
  {
    value: "noto_serif_devanagari",
    label: "Noto Serif Devanagari",
    stack: '"Noto Serif Devanagari", "Literata", Georgia, serif',
  },
  {
    value: "jetbrains_mono",
    label: "JetBrains Mono",
    stack: '"JetBrains Mono", "Noto Sans Devanagari", ui-monospace, monospace',
  },
] as const;
export type FontValue = (typeof FONTS)[number]["value"];

export const PAGE_WIDTHS = [
  { value: "narrow", label: "Narrow", maxWidth: "52ch" },
  { value: "medium", label: "Medium", maxWidth: "66ch" },
  { value: "wide", label: "Wide", maxWidth: "80ch" },
] as const;
export type PageWidthValue = (typeof PAGE_WIDTHS)[number]["value"];

export const FONT_SIZE = { min: 14, max: 28, step: 1 } as const;
export const LINE_HEIGHT = { min: 1.5, max: 2.2, step: 0.05 } as const;

export const FONT_SIZE_HINT = "Use a number from 14 to 28.";
export const LINE_HEIGHT_HINT = "Use a number from 1.5 to 2.2.";

/** Font size from the field: a whole number 14–28, else the hint. */
export function checkFontSize(raw: string): { value: number } | { error: string } {
  const value = Number(raw.trim());
  if (!raw.trim() || !Number.isInteger(value) || value < FONT_SIZE.min || value > FONT_SIZE.max)
    return { error: FONT_SIZE_HINT };
  return { value };
}

/** Line spacing from the field: 1.5–2.2, rounded to 2 decimals, else the hint. */
export function checkLineHeight(raw: string): { value: number } | { error: string } {
  const value = Number(raw.trim());
  if (!raw.trim() || !Number.isFinite(value) || value < LINE_HEIGHT.min || value > LINE_HEIGHT.max)
    return { error: LINE_HEIGHT_HINT };
  return { value: Math.round(value * 100) / 100 };
}

/** Time zones the browser knows, with `current` added when it is missing (never lose a saved value). */
export function timeZoneList(supported: readonly string[], current: string): string[] {
  const list = [...supported];
  if (!list.includes("UTC")) list.push("UTC");
  if (current && !list.includes(current)) list.push(current);
  return list.sort((a, b) => a.localeCompare(b));
}

/** Zones containing every word of `query` (case-insensitive; "_" matches a space). */
export function filterTimeZones(zones: readonly string[], query: string): string[] {
  const words = query.toLowerCase().replace(/_/g, " ").split(/\s+/).filter(Boolean);
  if (words.length === 0) return [...zones];
  return zones.filter((zone) => {
    const name = zone.toLowerCase().replace(/_/g, " ");
    return words.every((w) => name.includes(w));
  });
}

/** The browser's own time zone, or null. */
export function browserTimeZone(): string | null {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || null;
  } catch {
    return null;
  }
}

/** Browser time zones (`Intl.supportedValuesOf`), empty when the browser can't list them. */
export function supportedTimeZones(): string[] {
  try {
    return Intl.supportedValuesOf("timeZone");
  } catch {
    return [];
  }
}

/** "{n} of 10 recovery codes left." plus the warning when n ≤ 2. */
export function recoveryCountText(
  unused: number,
  total: number,
): {
  text: string;
  warn: boolean;
} {
  return { text: `${unused} of ${total || 10} recovery codes left.`, warn: unused <= 2 };
}

/** First server field message for a dotted key (e.g. `editor_prefs.font_size`) or its parent. */
export function meFieldError(fields: Record<string, string[]>, key: string): string | undefined {
  return fields[key]?.[0] ?? fields[key.split(".")[0] ?? key]?.[0];
}
