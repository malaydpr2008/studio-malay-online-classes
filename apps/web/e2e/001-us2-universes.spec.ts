import { tmpdir } from "node:os";
import { join } from "node:path";
import { expect, test as base, type Browser, type Locator, type Page } from "@playwright/test";
import {
  checkA11y,
  checkSmallScreen,
  collectConsoleErrors,
  gotoReady,
  switchTheme,
  THEMES,
} from "./support/a11y";
import { signIn } from "./support/auth";
import { OWNER } from "./support/users";

// Slice 001 US2 "The owner creates and opens a universe" (spec.md US2; contracts/ui.md §4, §6, §8).
// `seed_e2e` gives e2e-owner exactly one universe, the golden "Aryavarta" (slug `aryavarta`).
// The desktop tests run in order (they create universes); the 360-px run only reads.

async function saveOwnerSession(browser: Browser, baseURL: string, file: string): Promise<void> {
  const context = await browser.newContext({ baseURL });
  const page = await context.newPage();
  await signIn(page, OWNER);
  await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();
  await context.storageState({ path: file });
  await context.close();
}

/** Signs e2e-owner in once per worker (lazily: skipped tests never sign in) and reuses the session. */
const test = base.extend<object, { ownerState: string }>({
  ownerState: [
    async ({ browser }, provide, workerInfo) => {
      const file = join(
        tmpdir(),
        `studio-e2e-us2-${workerInfo.project.name}-${workerInfo.workerIndex}.json`,
      );
      await saveOwnerSession(browser, String(workerInfo.project.use.baseURL), file);
      await provide(file);
    },
    { scope: "worker" },
  ],
  storageState: async ({ ownerState }, provide) => provide(ownerState),
});

/** Text is not cut: the element shows all of its content (Devanagari matras included). */
async function expectNotClipped(locator: Locator): Promise<void> {
  const box = await locator.evaluate((el) => ({
    scrollHeight: el.scrollHeight,
    clientHeight: el.clientHeight,
    scrollWidth: el.scrollWidth,
    clientWidth: el.clientWidth,
  }));
  expect(box.scrollHeight).toBeLessThanOrEqual(box.clientHeight + 1);
  expect(box.scrollWidth).toBeLessThanOrEqual(box.clientWidth + 1);
}

/** The "Universe created" toast's Open action. */
async function openFromToast(page: Page): Promise<void> {
  const toast = page.locator("[data-sonner-toast]").filter({ hasText: "Universe created" });
  await expect(toast).toBeVisible();
  await toast.getByRole("button", { name: "Open" }).click();
}

async function createUniverse(page: Page, title: string): Promise<void> {
  await page.getByRole("button", { name: "New universe" }).first().click();
  const dialog = page.getByRole("dialog", { name: "New universe" });
  await expect(dialog.getByRole("textbox", { name: "Title" })).toBeFocused();
  await dialog.getByRole("textbox", { name: "Title" }).fill(title);
  await dialog.getByRole("button", { name: "Create" }).click();
  await expect(dialog).toHaveCount(0);
}

test.describe("universes (desktop)", () => {
  test.skip(({ isMobile }) => isMobile, "creates universes; the 360-px run is below");
  test.describe.configure({ mode: "serial" });

  test("the dashboard lists Aryavarta and passes axe in every theme", async ({ page }) => {
    const errors = collectConsoleErrors(page);
    await gotoReady(page, "/");
    await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();
    const card = page.getByRole("article", { name: "Aryavarta" });
    await expect(card).toBeVisible();
    await expect(card.getByRole("link", { name: "Aryavarta" })).toHaveAttribute(
      "href",
      "/projects/aryavarta",
    );
    await expect(card.getByText(/^Edited /)).toBeVisible();
    await expect(page.getByRole("button", { name: "Actions for Aryavarta" })).toBeVisible();
    await expect(page.getByRole("searchbox", { name: "Search universes" })).toBeVisible();
    const tabs = page.getByRole("tablist", { name: "Universe list" });
    await expect(tabs.getByRole("tab", { name: "Active" })).toHaveAttribute(
      "aria-selected",
      "true",
    );
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
    }
    await switchTheme(page, "light");

    await tabs.getByRole("tab", { name: "Archived" }).click();
    await expect(page).toHaveURL(/\?view=archived$/);
    await expect(page.getByText("No archived universes.")).toBeVisible();
    await tabs.getByRole("tab", { name: "Trash" }).click();
    await expect(page).toHaveURL(/\?view=trash$/);
    await expect(
      page.getByText("Trash is empty. Trashed universes are kept for 30 days."),
    ).toBeVisible();
    await tabs.getByRole("tab", { name: "Active" }).click();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole("article", { name: "Aryavarta" })).toBeVisible();
    expect(errors.filter((e) => !/Failed to load resource/.test(e))).toEqual([]);
  });

  test("a second Aryavarta gets its own address (scenario 2)", async ({ page }) => {
    await gotoReady(page, "/");
    await page.getByRole("button", { name: "New universe" }).first().click();
    const dialog = page.getByRole("dialog", { name: "New universe" });
    await expect(dialog).toBeVisible();
    await checkA11y(page, { include: "[role=dialog]" });
    await dialog.getByRole("button", { name: "Create" }).click();
    await expect(dialog.getByText("Enter a title.")).toBeVisible();
    await expect(dialog.getByRole("textbox", { name: "Title" })).toHaveAttribute(
      "aria-invalid",
      "true",
    );
    await dialog.getByRole("textbox", { name: "Title" }).fill("Aryavarta");
    await dialog.getByRole("button", { name: "Create" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByRole("article", { name: "Aryavarta" })).toHaveCount(2);
    // focus goes to the new card's title link
    await expect(page.locator('a[href="/projects/aryavarta-2"]')).toBeFocused();
    await openFromToast(page);
    await expect(page).toHaveURL(/\/projects\/aryavarta-2$/);
    await expect(
      page.getByRole("main").getByRole("heading", { level: 1, name: "Aryavarta" }),
    ).toBeVisible();
  });

  test("a universe opens by click and by URL, and survives a reload (scenarios 1, 3)", async ({
    page,
  }) => {
    await gotoReady(page, "/");
    await page.locator('a[href="/projects/aryavarta"]').click();
    await expect(page).toHaveURL(/\/projects\/aryavarta$/);
    const main = page.getByRole("main");
    await expect(main.getByRole("heading", { level: 1, name: "Aryavarta" })).toBeVisible();
    await expect(main.getByRole("link", { name: "Universe settings" })).toBeVisible();
    await expect(page.getByRole("banner")).toBeVisible();
    const binder = page.getByRole("complementary", { name: "Binder" });
    await expect(binder.getByRole("navigation", { name: "Universe" })).toBeVisible();
    await expect(binder.getByRole("link", { name: "Overview" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    const inspector = page.getByRole("complementary", { name: "Inspector" });
    await expect(inspector.getByRole("heading", { name: "Details" })).toBeVisible();
    await expect(inspector).toContainText("Owner");
    await expect(inspector).toContainText("/projects/aryavarta");
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
    }
    await switchTheme(page, "light");

    // pane state is kept across reloads
    await binder.getByRole("button", { name: "Hide binder" }).click();
    await expect(binder.getByRole("button", { name: "Show binder" })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
    await gotoReady(page, "/projects/aryavarta");
    await expect(
      page.getByRole("main").getByRole("heading", { level: 1, name: "Aryavarta" }),
    ).toBeVisible();
    await page
      .getByRole("complementary", { name: "Binder" })
      .getByRole("button", { name: "Show binder" })
      .click();
    await expect(
      page.getByRole("complementary", { name: "Binder" }).getByRole("link", { name: "Overview" }),
    ).toBeVisible();
  });

  test("the switcher lists universes and leads back to all of them", async ({ page }) => {
    await gotoReady(page, "/projects/aryavarta");
    await page.getByRole("button", { name: "Switch universe: Aryavarta" }).click();
    await expect(page.getByRole("menuitemradio", { name: "Aryavarta", checked: true })).toHaveCount(
      1,
    );
    // the golden universe, "Reader Check" (seed_e2e) and the second Aryavarta
    await expect(page.getByRole("menuitemradio", { name: "Reader Check" })).toBeVisible();
    await checkA11y(page, { include: "[role=menu]" });
    await page.getByRole("menuitem", { name: "All universes" }).click();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();
  });

  test("search filters the list and can be cleared", async ({ page }) => {
    await gotoReady(page, "/");
    const search = page.getByRole("searchbox", { name: "Search universes" });
    await search.fill("zzz-nothing");
    await expect(page).toHaveURL(/q=zzz-nothing/);
    await expect(page.getByText("No universes match zzz-nothing.")).toBeVisible();
    await page.getByRole("button", { name: "Clear search" }).click();
    await expect(page.getByRole("article", { name: "Aryavarta" }).first()).toBeVisible();
    await expect(search).toBeFocused();
    await search.fill("arya");
    await expect(page).toHaveURL(/q=arya/);
    await expect(page.getByRole("article", { name: "Aryavarta" })).toHaveCount(2);
    await search.press("Escape");
    await expect(search).toHaveValue("");
    await expect(page).toHaveURL(/\/$/);
  });

  test("a Devanagari title shows in full on the card and in the shell", async ({ page }) => {
    await gotoReady(page, "/");
    await createUniverse(page, "आर्यावर्त");
    const card = page.getByRole("article", { name: "आर्यावर्त" });
    await expect(card).toBeVisible();
    await expectNotClipped(card.getByRole("heading", { name: "आर्यावर्त" }));
    await openFromToast(page);
    // a title without Latin letters gets the slug "universe"
    await expect(page).toHaveURL(/\/projects\/universe$/);
    const h1 = page.getByRole("main").getByRole("heading", { level: 1, name: "आर्यावर्त" });
    await expect(h1).toBeVisible();
    await expectNotClipped(h1);
  });

  test("an unknown address shows Universe not found", async ({ page }) => {
    await gotoReady(page, "/projects/no-such-universe");
    await expect(page.getByRole("heading", { level: 1, name: "Universe not found" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Back to universes" })).toBeVisible();
    await checkA11y(page);
  });
});

test.describe("universes at 360 × 740", () => {
  test.skip(({ isMobile }) => !isMobile, "runs in the mobile project only");
  test.use({ viewport: { width: 360, height: 740 } });

  test("dashboard and shell fit, and the panes open as drawers", async ({ page }) => {
    await gotoReady(page, "/");
    await expect(page.getByRole("article", { name: "Aryavarta" }).first()).toBeVisible();
    await checkSmallScreen(page);
    await checkA11y(page);

    await gotoReady(page, "/projects/aryavarta");
    await expect(
      page.getByRole("main").getByRole("heading", { level: 1, name: "Aryavarta" }),
    ).toBeVisible();
    await expect(page.getByRole("complementary", { name: "Binder" })).toBeHidden();
    await checkSmallScreen(page);
    await checkA11y(page);

    const openBinder = page.getByRole("button", { name: "Open binder" });
    await openBinder.click();
    const drawer = page.getByRole("dialog", { name: "Binder" });
    await expect(drawer.getByRole("navigation", { name: "Universe" })).toBeVisible();
    await checkA11y(page, { include: "[role=dialog]" });
    await page.keyboard.press("Escape");
    await expect(drawer).toHaveCount(0);
    await expect(openBinder).toBeFocused();

    await page.getByRole("button", { name: "Open details" }).click();
    const details = page.getByRole("dialog", { name: "Details" });
    await expect(details).toContainText("/projects/aryavarta");
    await details.getByRole("button", { name: "Close" }).click();
    await expect(details).toHaveCount(0);
  });
});
