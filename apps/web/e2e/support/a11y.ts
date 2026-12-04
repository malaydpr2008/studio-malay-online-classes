import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const THEMES = ["light", "sepia", "dark"] as const;
export type Theme = (typeof THEMES)[number];

/** The page's React code is running (components/shell/HydrationMarker.tsx). */
export async function waitHydrated(page: Page): Promise<void> {
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

/** `page.goto` that returns once the page is hydrated, so forms are never sent before React runs. */
export async function gotoReady(page: Page, url: string): Promise<void> {
  await page.goto(url);
  await waitHydrated(page);
}

/**
 * axe with the WCAG 2.2 AA rule set (docs/07 §8); fails the test on any violation. The dev server
 * may reload a page once while it compiles a route ("Execution context was destroyed"): then wait
 * for the reloaded page and check again.
 * While a modal dialog or menu is open, pass `include` (e.g. "[role=dialog]"): Radix hides the rest
 * of the page with aria-hidden and traps focus, which axe would report for the skip link behind it.
 */
/**
 * Wait until finite animations and transitions are done (theme colour transitions, dialog fade/zoom).
 * axe reads computed colours, so mid-transition it sees blended colours and reports false contrast
 * failures; slower machines (GitHub runners) catch them more often. Infinite ones (spinners) are ignored.
 */
export async function waitAnimationsSettled(page: Page): Promise<void> {
  // two frames, so transitions started by the last change (e.g. data-theme) exist before we look
  await page.evaluate(
    () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r(null)))),
  );
  await page.waitForFunction(
    () =>
      document
        .getAnimations()
        .every((a) => a.playState !== "running" || a.effect?.getTiming().iterations === Infinity),
    undefined,
    { timeout: 10_000 },
  );
}

export async function checkA11y(page: Page, options: { include?: string } = {}): Promise<void> {
  for (let attempt = 1; ; attempt++) {
    await waitHydrated(page);
    try {
      await waitAnimationsSettled(page);
      let builder = new AxeBuilder({ page }).withTags([
        "wcag2a",
        "wcag2aa",
        "wcag21a",
        "wcag21aa",
        "wcag22aa",
      ]);
      if (options.include) builder = builder.include(options.include);
      const results = await builder.analyze();
      expect(results.violations).toEqual([]);
      return;
    } catch (error) {
      const reloaded =
        error instanceof Error && /context was destroyed|navigation/i.test(error.message);
      if (!reloaded || attempt >= 3) throw error;
      await page.waitForLoadState("load");
    }
  }
}

/** Theme for the next navigations (contracts/ui.md §8: set localStorage before goto). */
export async function presetTheme(page: Page, theme: Theme): Promise<void> {
  await page.addInitScript((t) => localStorage.setItem("studio-theme", t), theme);
}

/** Switch the theme of the page already shown (same as the pre-paint script would). */
export async function switchTheme(page: Page, theme: Theme): Promise<void> {
  await page.evaluate((t) => {
    localStorage.setItem("studio-theme", t);
    document.documentElement.setAttribute("data-theme", t);
  }, theme);
  await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
}

/** 360-px checks: no horizontal scroll and 44-px targets for visible buttons, links and inputs. */
export async function checkSmallScreen(page: Page): Promise<void> {
  // dialogs open with a zoom-in: measure once nothing is animating any more
  await page.waitForFunction(() =>
    document.getAnimations().every((a) => a.playState !== "running"),
  );
  const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(scrollWidth).toBeLessThanOrEqual(360);
  const small = await page.evaluate(() =>
    Array.from(document.querySelectorAll<HTMLElement>("button, a[href], input, [role=checkbox]"))
      .filter((el) => {
        // a small box inside a label counts with the label's hit area (e.g. "I have saved…")
        const label = el.getAttribute("role") === "checkbox" ? el.closest("label") : null;
        const r = (label ?? el).getBoundingClientRect();
        const style = getComputedStyle(el);
        const hidden =
          r.width === 0 ||
          style.visibility === "hidden" ||
          el.closest(".sr-only") !== null ||
          el.classList.contains("sr-only") ||
          (el instanceof HTMLInputElement && el.type === "hidden");
        // icon-only controls (no visible text) must also be 44 px wide
        const iconOnly = !(el.textContent ?? "").trim() && el.tagName !== "INPUT";
        return !hidden && (r.height < 44 || (iconOnly && r.width < 44));
      })
      .map(
        (el) =>
          `${el.tagName.toLowerCase()} "${el.textContent?.trim() || el.getAttribute("aria-label") || el.id}"`,
      ),
  );
  expect(small).toEqual([]);
}

/** Console errors (incl. CSP reports) collected for the test. */
export function collectConsoleErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
  });
  page.on("pageerror", (err) => errors.push(err.message));
  return errors;
}

/** `checkSmallScreen` at 360 × 740 for the page as it is now, then the old viewport again. */
export async function checkAtSmallScreen(page: Page): Promise<void> {
  const before = page.viewportSize();
  await page.setViewportSize({ width: 360, height: 740 });
  try {
    await checkSmallScreen(page);
  } finally {
    if (before) await page.setViewportSize(before);
  }
}
