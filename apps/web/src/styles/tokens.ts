// Mirror of tokens.css for tests and canvas code that needs raw values. tests/tokens-contrast.test.ts
// fails if the two files disagree, so edit both together.
export const THEMES = ["light", "sepia", "dark"] as const;
export type Theme = (typeof THEMES)[number];

export const TOKEN_NAMES = [
  "bg-canvas",
  "bg-paper",
  "bg-panel",
  "text-primary",
  "text-muted",
  "accent-ink",
  "border-subtle",
  "focus-ring",
  "status-idea",
  "status-outline",
  "status-first-draft",
  "status-revised",
  "status-finalized",
  "conflict-error",
  "conflict-warning",
  "conflict-info",
  "canon-draft",
  "canon-alternate",
  "canon-retired",
  "on-accent",
  "scrim",
] as const;
export type TokenName = (typeof TOKEN_NAMES)[number];

export const TOKENS: Record<Theme, Record<TokenName, string>> = {
  light: {
    "bg-canvas": "#f3efe6",
    "bg-paper": "#fffdf8",
    "bg-panel": "#ece6da",
    "text-primary": "#1f1b16",
    "text-muted": "#5a5247",
    "accent-ink": "#1d4b75",
    "border-subtle": "#867b69",
    "focus-ring": "#1d4b75",
    "status-idea": "#6f6a61",
    "status-outline": "#8a5a00",
    "status-first-draft": "#9a4a12",
    "status-revised": "#2d5f8a",
    "status-finalized": "#2e6b3a",
    "conflict-error": "#b3261e",
    "conflict-warning": "#8a5a00",
    "conflict-info": "#2d5f8a",
    "canon-draft": "#6f6a61",
    "canon-alternate": "#6a3d8f",
    "canon-retired": "#7a7468",
    "on-accent": "#ffffff",
    scrim: "#1f1b16",
  },
  sepia: {
    "bg-canvas": "#eadfc8",
    "bg-paper": "#f5ebd7",
    "bg-panel": "#e4d5b8",
    "text-primary": "#33281c",
    "text-muted": "#5e4d3a",
    "accent-ink": "#6e3510",
    "border-subtle": "#85705a",
    "focus-ring": "#6e3510",
    "status-idea": "#6b5e4e",
    "status-outline": "#7d5100",
    "status-first-draft": "#8c4210",
    "status-revised": "#2b587f",
    "status-finalized": "#2b6234",
    "conflict-error": "#a3221b",
    "conflict-warning": "#7d5100",
    "conflict-info": "#2b587f",
    "canon-draft": "#6b5e4e",
    "canon-alternate": "#633a85",
    "canon-retired": "#6e6150",
    "on-accent": "#fffdf8",
    scrim: "#33281c",
  },
  dark: {
    "bg-canvas": "#141518",
    "bg-paper": "#1c1e23",
    "bg-panel": "#24272d",
    "text-primary": "#ece7de",
    "text-muted": "#aba499",
    "accent-ink": "#93bdeb",
    "border-subtle": "#6c717b",
    "focus-ring": "#93bdeb",
    "status-idea": "#a39d93",
    "status-outline": "#e0b450",
    "status-first-draft": "#ee9a5f",
    "status-revised": "#7fb2e5",
    "status-finalized": "#7cc88c",
    "conflict-error": "#f2837a",
    "conflict-warning": "#e0b450",
    "conflict-info": "#7fb2e5",
    "canon-draft": "#a39d93",
    "canon-alternate": "#c19be6",
    "canon-retired": "#8f8a82",
    "on-accent": "#141518",
    scrim: "#000000",
  },
};

const BACKGROUNDS = ["bg-canvas", "bg-paper", "bg-panel"] as const;

/** Text on any background: WCAG 2.2 AA normal text (4.5:1). */
export const TEXT_PAIRS: ReadonlyArray<readonly [TokenName, TokenName]> = (
  ["text-primary", "text-muted", "accent-ink"] as const
).flatMap((fg) => BACKGROUNDS.map((bg) => [fg, bg] as const));

/** Non-text UI (borders, focus ring, status dots, conflict badges): WCAG 2.2 AA 1.4.11 (3:1). */
export const UI_PAIRS: ReadonlyArray<readonly [TokenName, TokenName]> = TOKEN_NAMES.filter(
  (name) =>
    name === "border-subtle" ||
    name === "focus-ring" ||
    name.startsWith("status-") ||
    name.startsWith("conflict-") ||
    name.startsWith("canon-"),
).flatMap((fg) => (["bg-paper", "bg-panel"] as const).map((bg) => [fg, bg] as const));

/**
 * Text and icons on filled buttons: WCAG 2.2 AA normal text (4.5:1)
 * (docs/guides/03-frontend-playbook.md §2.1 step 3; ADR-0014 decision 3). `scrim` has no pair.
 */
export const FILL_PAIRS: ReadonlyArray<readonly [TokenName, TokenName]> = [
  ["on-accent", "accent-ink"],
  ["on-accent", "conflict-error"],
];

/**
 * TOTP QR codes stay black on white in every theme, or phone scanners fail
 * (specs/001-accounts-universe-workspace/contracts/ui.md §0).
 */
export const QR_COLORS = { dark: "#000000", light: "#ffffff" } as const;

export function relativeLuminance(hex: string): number {
  const value = hex.replace("#", "");
  const channels = [0, 2, 4].map((i) => parseInt(value.slice(i, i + 2), 16) / 255);
  const [r, g, b] = channels.map((c) =>
    c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4,
  ) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrastRatio(a: string, b: string): number {
  const [hi, lo] = [relativeLuminance(a), relativeLuminance(b)].sort((x, y) => y - x) as [
    number,
    number,
  ];
  return (hi + 0.05) / (lo + 0.05);
}
