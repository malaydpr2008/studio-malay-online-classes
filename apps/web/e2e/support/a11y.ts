import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const THEMES = ["light", "sepia", "dark"] as const;
export type Theme = (typeof THEMES)[number];

/** axe with the WCAG 2.2 AA rule set (docs/07 §8); fails the test on any violation. */
export async function checkA11y(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(results.violations).toEqual([]);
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
  const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(scrollWidth).toBeLessThanOrEqual(360);
  const small = await page.evaluate(() =>
    Array.from(document.querySelectorAll<HTMLElement>("button, a[href], input, [role=checkbox]"))
      .filter((el) => {
        const r = el.getBoundingClientRect();
        const style = getComputedStyle(el);
        const hidden =
          r.width === 0 ||
          style.visibility === "hidden" ||
          el.closest(".sr-only") !== null ||
          el.classList.contains("sr-only") ||
          (el instanceof HTMLInputElement && el.type === "hidden");
        return !hidden && r.height < 44;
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
