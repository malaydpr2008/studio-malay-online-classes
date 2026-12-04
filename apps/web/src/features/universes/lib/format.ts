/**
 * Dates on cards and in the Inspector (contracts/ui.md §0 Dates). Display only; pure and unit-tested.
 * Relative: "Edited just now" (< 60 s), "Edited 5 minutes ago", "Edited yesterday", …
 * Absolute: en-IN medium date in the user's time zone, e.g. "3 Jan 2027".
 */
const UNITS: [Intl.RelativeTimeFormatUnit, number][] = [
  ["year", 365 * 24 * 3600],
  ["month", 30 * 24 * 3600],
  ["week", 7 * 24 * 3600],
  ["day", 24 * 3600],
  ["hour", 3600],
  ["minute", 60],
];

/** "just now", "5 minutes ago", "yesterday", "2 hours ago" … */
export function relativeTime(iso: string, now: Date = new Date()): string {
  const seconds = (new Date(iso).getTime() - now.getTime()) / 1000;
  const abs = Math.abs(seconds);
  if (abs < 60) return "just now";
  const rtf = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
  for (const [unit, size] of UNITS) {
    if (abs >= size) return rtf.format(Math.trunc(seconds / size), unit);
  }
  return "just now";
}

export function editedLabel(iso: string, now: Date = new Date()): string {
  return `Edited ${relativeTime(iso, now)}`;
}

function safeZone(timeZone: string | undefined): string | undefined {
  if (!timeZone) return undefined;
  try {
    new Intl.DateTimeFormat("en-IN", { timeZone });
    return timeZone;
  } catch {
    return undefined;
  }
}

/** "3 Jan 2027" in the user's time zone. */
export function absoluteDate(iso: string, timeZone?: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeZone: safeZone(timeZone),
  }).format(new Date(iso));
}

/** Date and time for `<time title>`. */
export function absoluteDateTime(iso: string, timeZone?: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: safeZone(timeZone),
  }).format(new Date(iso));
}

/** First 3 genres, then "+N" (contracts/ui.md §4 UniverseCard). */
export function visibleGenres(
  genres: readonly string[],
  max = 3,
): { shown: string[]; more: number } {
  return { shown: genres.slice(0, max), more: Math.max(0, genres.length - max) };
}

/** Paragraphs of the plain-text description (blocks are separated by a blank line). */
export function descriptionParagraphs(text: string): string[] {
  return text
    .split(/\n{2,}/)
    .map((p) => p.trim())
    .filter(Boolean);
}

const ROLE_LABELS: Record<string, string> = {
  owner: "Owner",
  editor: "Editor",
  illustrator: "Illustrator",
  reader: "Reader",
};

export function roleLabel(role: string): string {
  return ROLE_LABELS[role] ?? role;
}
