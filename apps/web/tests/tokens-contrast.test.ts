import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  FILL_PAIRS,
  THEMES,
  TOKENS,
  TOKEN_NAMES,
  TEXT_PAIRS,
  UI_PAIRS,
  contrastRatio,
} from "@/styles/tokens";

// docs/07-ui-and-information-architecture.md §5: WCAG 2.2 AA in Light, Sepia and Dark.
describe.each(THEMES)("%s theme", (theme) => {
  const t = TOKENS[theme];

  it.each(TEXT_PAIRS)("text %s on %s ≥ 4.5:1", (fg, bg) => {
    expect(contrastRatio(t[fg], t[bg])).toBeGreaterThanOrEqual(4.5);
  });

  it.each(UI_PAIRS)("UI %s on %s ≥ 3:1", (fg, bg) => {
    expect(contrastRatio(t[fg], t[bg])).toBeGreaterThanOrEqual(3);
  });

  // Filled buttons (playbook §2.1 step 3): on-accent text on accent-ink / conflict-error fills.
  it.each(FILL_PAIRS)("fill %s on %s ≥ 4.5:1", (fg, bg) => {
    expect(contrastRatio(t[fg], t[bg])).toBeGreaterThanOrEqual(4.5);
  });
});

describe("tokens.ts mirrors tokens.css", () => {
  const css = readFileSync(resolve(process.cwd(), "src/styles/tokens.css"), "utf8");

  function block(theme: string): Record<string, string> {
    // light is also the :root default block
    const selector =
      theme === "light" ? ':root[data-theme="light"] {' : `:root[data-theme="${theme}"] {`;
    const start = css.indexOf(selector);
    expect(start, `missing block for ${theme}`).toBeGreaterThan(-1);
    const body = css.slice(start, css.indexOf("}", start));
    return Object.fromEntries(
      [...body.matchAll(/--([a-z-]+):\s*(#[0-9a-f]{6});/g)].map((m) => [m[1], m[2]]),
    );
  }

  it.each(THEMES)("%s values match", (theme) => {
    const values = block(theme);
    for (const name of TOKEN_NAMES)
      expect(values[name], `${theme} --${name}`).toBe(TOKENS[theme][name]);
    expect(Object.keys(values).sort()).toEqual([...TOKEN_NAMES].sort());
  });
});

describe("contrastRatio", () => {
  it("is 21 for black on white and symmetric", () => {
    expect(contrastRatio("#000000", "#ffffff")).toBeCloseTo(21, 5);
    expect(contrastRatio("#ffffff", "#000000")).toBeCloseTo(21, 5);
  });
  it("catches a low-contrast pair", () => {
    expect(contrastRatio("#999999", "#aaaaaa")).toBeLessThan(3);
  });
});
