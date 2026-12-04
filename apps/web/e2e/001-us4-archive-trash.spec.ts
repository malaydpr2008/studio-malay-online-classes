import { expect, type Page } from "@playwright/test";
import {
  checkA11y,
  checkSmallScreen,
  collectConsoleErrors,
  gotoReady,
  THEMES,
  switchTheme,
} from "./support/a11y";
import {
  apiCall,
  createUniverseViaApi,
  signedInTest,
  uniqueTitle,
  type SeedUniverse,
} from "./support/session";
import { OWNER, SECOND } from "./support/users";

// Slice 001 US4 "The owner edits, archives, restores and trashes a universe" (spec.md US4 1–5, 7, 8;
// contracts/ui.md §4, §6, §7, §8). Every test works on universes it creates (unique titles, shown
// through `?q=`), so specs running in parallel never move each other's cards.

const asOwner = signedInTest(OWNER, "us4-owner");
const asSecond = signedInTest(SECOND, "us4-second");

function toast(page: Page, text: string) {
  return page.locator("[data-sonner-toast]").filter({ hasText: text });
}

async function dashboard(page: Page, view: "active" | "archived" | "trash", q: string) {
  const params = new URLSearchParams({ q });
  if (view !== "active") params.set("view", view);
  await gotoReady(page, `/?${params.toString()}`);
  await expect(
    page.getByRole("tab", { name: view[0]!.toUpperCase() + view.slice(1) }),
  ).toHaveAttribute("aria-selected", "true");
}

async function cardAction(page: Page, title: string, item: string) {
  await page.getByRole("button", { name: `Actions for ${title}` }).click();
  await page.getByRole("menuitem", { name: item }).click();
}

async function projectRevision(page: Page, id: string): Promise<number> {
  const result = await apiCall(page, "GET", `/api/v1/projects/${id}/`);
  expect(result.status).toBe(200);
  return (result.body as SeedUniverse).revision;
}

asOwner.describe("archive and trash (desktop)", () => {
  asOwner.skip(({ isMobile }) => isMobile, "the 360-px run is below");

  asOwner(
    "a new subtitle shows on the card and the revision goes up by 1 (US4-1)",
    async ({ page }) => {
      await gotoReady(page, "/");
      const universe = await createUniverseViaApi(page, uniqueTitle("Subtitle"));
      const before = await projectRevision(page, universe.id);
      await gotoReady(page, `/projects/${universe.slug}/settings/general`);
      await page.getByRole("textbox", { name: "Subtitle" }).fill("मानसून की गाथा");
      await page.getByRole("button", { name: "Save changes" }).click();
      await expect(toast(page, "Changes saved")).toBeVisible();
      // focus stays on Save after success
      await expect(page.getByRole("button", { name: "Save changes" })).toBeFocused();
      expect(await projectRevision(page, universe.id)).toBe(before + 1);

      await dashboard(page, "active", universe.title);
      await expect(
        page.getByRole("article", { name: universe.title }).getByText("मानसून की गाथा"),
      ).toBeVisible();
    },
  );

  asOwner(
    "archive from the card, read-only pages, unarchive from the notice (US4-2, 3)",
    async ({ page }) => {
      const errors = collectConsoleErrors(page);
      await gotoReady(page, "/");
      const tag = uniqueTitle("Shelf");
      const older = await createUniverseViaApi(page, `${tag} one`);
      const newer = await createUniverseViaApi(page, `${tag} two`);
      await dashboard(page, "active", tag);
      await expect(page.getByRole("article")).toHaveCount(2);

      await cardAction(page, newer.title, "Archive");
      await expect(toast(page, "Archived")).toBeVisible();
      await expect(page.getByRole("article", { name: newer.title })).toHaveCount(0);
      // focus moves to the next card's link
      await expect(page.getByRole("link", { name: older.title })).toBeFocused();

      await page.getByRole("tab", { name: "Archived" }).click();
      const card = page.getByRole("article", { name: newer.title });
      await expect(card.getByText("Archived", { exact: true })).toBeVisible();

      // read-only everywhere: notice, no edit controls
      await gotoReady(page, `/projects/${newer.slug}`);
      const notice = page.getByRole("status").filter({ hasText: "This universe is archived" });
      await expect(notice).toBeVisible();
      await expect(page.getByRole("link", { name: "Add a description" })).toHaveCount(0);
      await gotoReady(page, `/projects/${newer.slug}/settings/general`);
      await expect(page.getByRole("button", { name: "Save changes" })).toHaveCount(0);
      await expect(page.getByRole("textbox", { name: "Title", exact: true })).toHaveCount(0);
      const danger = page.getByRole("region", { name: "Danger zone" });
      await expect(danger.getByRole("button", { name: "Unarchive universe" })).toBeVisible();
      await expect(danger.getByRole("button", { name: "Move to Trash" })).toHaveCount(0);
      await checkA11y(page);

      await page.getByRole("button", { name: "Unarchive", exact: true }).click();
      await expect(toast(page, "Unarchived")).toBeVisible();
      await expect(notice).toHaveCount(0);
      await expect(page.getByRole("heading", { level: 1, name: "Settings" })).toBeFocused();
      await expect(page.getByRole("button", { name: "Save changes" })).toBeVisible();

      await dashboard(page, "active", tag);
      await expect(page.getByRole("article")).toHaveCount(2);
      expect(errors.filter((e) => !/Failed to load resource/.test(e))).toEqual([]);
    },
  );

  asOwner("Undo on the Archived toast brings the card back", async ({ page }) => {
    await gotoReady(page, "/");
    const universe = await createUniverseViaApi(page, uniqueTitle("Undo"));
    await dashboard(page, "active", universe.title);
    await cardAction(page, universe.title, "Archive");
    await toast(page, "Archived").getByRole("button", { name: "Undo" }).click();
    await expect(page.getByRole("article", { name: universe.title })).toBeVisible();
  });

  asOwner(
    "trash, not found, restore unchanged, then delete forever (US4-4, 5)",
    async ({ page }) => {
      await gotoReady(page, "/");
      const universe = await createUniverseViaApi(page, uniqueTitle("Bin"), {
        subtitle: "Keep me",
      });
      await dashboard(page, "active", universe.title);
      await cardAction(page, universe.title, "Move to Trash");
      const confirm = page.getByRole("alertdialog", { name: `Move ${universe.title} to Trash?` });
      await expect(confirm).toContainText("You can restore it from Trash for 30 days.");
      for (const theme of THEMES) {
        await switchTheme(page, theme);
        await checkA11y(page, { include: "[role=alertdialog]" });
      }
      await switchTheme(page, "light");
      await confirm.getByRole("button", { name: "Move to Trash" }).click();
      await expect(confirm).toHaveCount(0);
      await expect(toast(page, "Moved to Trash")).toBeVisible();
      await expect(page.getByRole("article", { name: universe.title })).toHaveCount(0);
      // no card left: focus on the active tab
      await expect(page.getByRole("tab", { name: "Active" })).toBeFocused();

      await gotoReady(page, `/projects/${universe.slug}`);
      await expect(
        page.getByRole("heading", { level: 1, name: "Universe not found" }),
      ).toBeVisible();

      await dashboard(page, "trash", universe.title);
      const card = page.getByRole("article", { name: universe.title });
      await expect(card.getByText(/^Deletes forever on /)).toBeVisible();
      await page.getByRole("button", { name: `Restore ${universe.title}` }).click();
      await expect(toast(page, "Restored")).toBeVisible();
      await expect(card).toHaveCount(0);

      await gotoReady(page, `/projects/${universe.slug}`);
      await expect(
        page.getByRole("main").getByRole("heading", { level: 1, name: universe.title }),
      ).toBeVisible();
      await expect(page.getByRole("main").getByText("Keep me")).toBeVisible();

      // trash it again from Settings → Danger zone, then delete it forever
      await gotoReady(page, `/projects/${universe.slug}/settings/general`);
      await page
        .getByRole("region", { name: "Danger zone" })
        .getByRole("button", { name: "Move to Trash" })
        .click();
      await page
        .getByRole("alertdialog", { name: `Move ${universe.title} to Trash?` })
        .getByRole("button", { name: "Move to Trash" })
        .click();
      await expect(page).toHaveURL(/\/$/);
      await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();

      await dashboard(page, "trash", universe.title);
      await page.getByRole("button", { name: `Delete ${universe.title} forever` }).click();
      const purge = page.getByRole("alertdialog", { name: `Delete ${universe.title} forever?` });
      await expect(purge).toContainText("It can't be undone.");
      const typed = purge.getByRole("textbox", { name: `Type ${universe.title} to confirm` });
      const button = purge.getByRole("button", { name: "Delete forever" });
      await typed.fill(universe.title.toLowerCase());
      await expect(button).toBeDisabled();
      await typed.fill(`${universe.title} `);
      await expect(button).toBeDisabled();
      await checkA11y(page, { include: "[role=alertdialog]" });
      await typed.fill(universe.title);
      await button.click();
      await expect(purge).toHaveCount(0);
      await expect(toast(page, "Deleted forever")).toBeVisible();
      await expect(page.getByRole("article", { name: universe.title })).toHaveCount(0);

      // gone for good: not even in Trash
      const trashed = await apiCall(page, "GET", "/api/v1/projects/?trashed=true&limit=200");
      const ids = (trashed.body as { results: { id: string }[] }).results.map((p) => p.id);
      expect(ids).not.toContain(universe.id);
    },
  );

  asOwner(
    "a save from an old tab after archiving is refused in place (US4-7)",
    async ({ page }) => {
      await gotoReady(page, "/");
      const universe = await createUniverseViaApi(page, uniqueTitle("Old tab"));
      await gotoReady(page, `/projects/${universe.slug}/settings/general`);
      const archived = await apiCall(page, "POST", `/api/v1/projects/${universe.id}/archive/`);
      expect(archived.status).toBe(200);
      await page.getByRole("textbox", { name: "Subtitle" }).fill("Too late");
      await page.getByRole("button", { name: "Save changes" }).click();
      await expect(
        page
          .getByRole("alert")
          .filter({ hasText: "This universe is archived. Unarchive it to make changes." }),
      ).toBeVisible();
      await expect(page.getByRole("button", { name: "Save changes" })).toHaveCount(0);
      await expect(
        page.getByRole("status").filter({ hasText: "This universe is archived" }),
      ).toBeVisible();
    },
  );
});

asSecond.describe("a reader", () => {
  asSecond("never sees owner controls (US4-8)", async ({ page }) => {
    await gotoReady(page, "/?q=Reader%20Check");
    const card = page.getByRole("article", { name: "Reader Check" });
    await expect(card).toBeVisible();
    await expect(page.getByRole("button", { name: "Actions for Reader Check" })).toHaveCount(0);

    await gotoReady(page, "/projects/reader-check");
    await expect(
      page.getByRole("status").filter({ hasText: "You can read this universe but not change it." }),
    ).toBeVisible();
    await expect(page.getByRole("button", { name: "Unarchive" })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Add a description" })).toHaveCount(0);

    await gotoReady(page, "/projects/reader-check/settings/general");
    await expect(page.getByRole("heading", { level: 2, name: "General" })).toBeVisible();
    await expect(page.getByRole("textbox")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Save changes" })).toHaveCount(0);
    await expect(page.getByRole("region", { name: "Danger zone" })).toHaveCount(0);
    await expect(page.getByText("Reader Check", { exact: true }).first()).toBeVisible();
    await checkA11y(page);
  });
});

asOwner.describe("archive and trash at 360 × 740", () => {
  asOwner.skip(({ isMobile }) => !isMobile, "runs in the mobile project only");
  asOwner.use({ viewport: { width: 360, height: 740 } });

  asOwner("the Trash view and its dialogs fit", async ({ page }) => {
    await gotoReady(page, "/");
    const universe = await createUniverseViaApi(page, uniqueTitle("Small bin"));
    const trashed = await apiCall(page, "DELETE", `/api/v1/projects/${universe.id}/`);
    expect(trashed.status).toBe(204);
    await dashboard(page, "trash", universe.title);
    await expect(page.getByRole("article", { name: universe.title })).toBeVisible();
    await checkSmallScreen(page);
    await checkA11y(page);
    await page.getByRole("button", { name: `Delete ${universe.title} forever` }).click();
    await expect(page.getByRole("alertdialog")).toBeVisible();
    await checkSmallScreen(page);
    await checkA11y(page, { include: "[role=alertdialog]" });
    await page.keyboard.press("Escape");
    // no Radix trigger here: focus still returns to the button that opened the dialog
    await expect(
      page.getByRole("button", { name: `Delete ${universe.title} forever` }),
    ).toBeFocused();
    await page.getByRole("button", { name: `Restore ${universe.title}` }).click();
    await expect(toast(page, "Restored")).toBeVisible();
  });
});
