import { expect, type Page } from "@playwright/test";
import {
  checkA11y,
  checkSmallScreen,
  collectConsoleErrors,
  gotoReady,
  switchTheme,
  THEMES,
} from "./support/a11y";
import { createUniverseViaApi, signedInTest, uniqueTitle } from "./support/session";
import { OWNER, SECOND } from "./support/users";

// Slice 001 US3 "Private by default" (spec.md US3-2, US3-4; contracts/ui.md §6, §7, §8).
// `seed_e2e`: "Aryavarta" (`/projects/aryavarta`) belongs to e2e-owner; e2e-second is not a member.
// The conflict tests work on universes they create, so parallel specs never see their edits.

const asSecond = signedInTest(SECOND, "us3-second");
const asOwner = signedInTest(OWNER, "us3-owner");

asSecond.describe("a non-member", () => {
  asSecond("sees Universe not found for someone else's universe (US3-2)", async ({ page }) => {
    await gotoReady(page, "/projects/aryavarta");
    await expect(page.getByRole("heading", { level: 1, name: "Universe not found" })).toBeVisible();
    await expect(
      page.getByText("This universe doesn't exist or you don't have access."),
    ).toBeVisible();
    // nothing of the universe leaks: no title, no binder
    await expect(page.getByRole("heading", { name: "Aryavarta" })).toHaveCount(0);
    await expect(page.getByRole("complementary", { name: "Binder" })).toHaveCount(0);
    await gotoReady(page, "/projects/aryavarta/settings/general");
    await expect(page.getByRole("heading", { level: 1, name: "Universe not found" })).toBeVisible();
    await expect(page.getByRole("textbox", { name: "Title", exact: true })).toHaveCount(0);
  });
});

async function openGeneral(page: Page, slug: string): Promise<void> {
  await gotoReady(page, `/projects/${slug}/settings/general`);
  await expect(page.getByRole("heading", { level: 2, name: "General" })).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Title", exact: true })).toBeVisible();
}

function toast(page: Page, text: string) {
  return page.locator("[data-sonner-toast]").filter({ hasText: text });
}

asOwner.describe("settings and conflicts (desktop)", () => {
  asOwner.skip(({ isMobile }) => isMobile, "the 360-px run is below");

  asOwner("two tabs: Reload keeps my edits, then saves (US3-4)", async ({ page, context }) => {
    const errors = collectConsoleErrors(page);
    await gotoReady(page, "/");
    const universe = await createUniverseViaApi(page, uniqueTitle("Conflict"));
    const tabB = await context.newPage();
    await openGeneral(page, universe.slug);
    await openGeneral(tabB, universe.slug);

    // tab A saves first
    await page.getByRole("textbox", { name: "Subtitle" }).fill("Saved in tab A");
    await page.getByRole("button", { name: "Save changes" }).click();
    await expect(toast(page, "Changes saved")).toBeVisible();

    // tab B still has the old revision
    const subtitleB = tabB.getByRole("textbox", { name: "Subtitle" });
    await subtitleB.fill("Typed in tab B");
    await tabB.getByRole("button", { name: "Save changes" }).click();
    const alert = tabB.getByRole("alert", { name: "Changed elsewhere" });
    await expect(alert).toBeVisible();
    await expect(alert).toContainText("your edits are kept in the form");
    await expect(alert.getByRole("button", { name: "Reload" })).toBeFocused();
    await expect(alert.getByRole("button", { name: "Overwrite with mine" })).toBeVisible();
    await checkA11y(tabB);

    await alert.getByRole("button", { name: "Reload" }).click();
    await expect(alert).toHaveCount(0);
    await expect(subtitleB).toHaveValue("Typed in tab B");
    await expect(subtitleB).toBeFocused();
    await expect(tabB.getByText("Saved elsewhere: Saved in tab A")).toBeVisible();

    await tabB.getByRole("button", { name: "Save changes" }).click();
    await expect(toast(tabB, "Changes saved")).toBeVisible();
    await expect(tabB.getByText(/^Saved elsewhere/)).toHaveCount(0);

    // the saved value is what the server has now
    await openGeneral(page, universe.slug);
    await expect(page.getByRole("textbox", { name: "Subtitle" })).toHaveValue("Typed in tab B");
    expect(errors.filter((e) => !/Failed to load resource/.test(e))).toEqual([]);
  });

  asOwner(
    "Overwrite with mine sends my changes over the other tab's",
    async ({ page, context }) => {
      await gotoReady(page, "/");
      const universe = await createUniverseViaApi(page, uniqueTitle("Overwrite"));
      const tabB = await context.newPage();
      await openGeneral(page, universe.slug);
      await openGeneral(tabB, universe.slug);

      await page.getByRole("textbox", { name: "Subtitle" }).fill("From tab A");
      await page.getByRole("button", { name: "Save changes" }).click();
      await expect(toast(page, "Changes saved")).toBeVisible();

      const newTitle = `${universe.title} renamed`;
      await tabB.getByRole("textbox", { name: "Title", exact: true }).fill(newTitle);
      await tabB.keyboard.press("Control+s");
      const alert = tabB.getByRole("alert", { name: "Changed elsewhere" });
      await alert.getByRole("button", { name: "Overwrite with mine" }).click();
      await expect(toast(tabB, "Changes saved")).toBeVisible();
      await expect(alert).toHaveCount(0);

      // only the changed field was sent: tab A's subtitle survives
      await openGeneral(page, universe.slug);
      await expect(page.getByRole("textbox", { name: "Title", exact: true })).toHaveValue(newTitle);
      await expect(page.getByRole("textbox", { name: "Subtitle" })).toHaveValue("From tab A");
    },
  );

  asOwner("the form edits every field; a new address moves the page", async ({ page }) => {
    await gotoReady(page, "/");
    const universe = await createUniverseViaApi(page, uniqueTitle("Fields"));
    await openGeneral(page, universe.slug);
    await expect(page.getByRole("navigation", { name: "Settings" })).toBeVisible();
    await expect(page.getByRole("link", { name: "General" })).toHaveAttribute(
      "aria-current",
      "page",
    );

    const address = page.getByRole("textbox", { name: "Address" });
    await address.fill("Bad Address");
    await page.getByRole("button", { name: "Save changes" }).click();
    await expect(page.getByText("Use only lowercase letters, numbers and hyphens.")).toBeVisible();
    await expect(address).toBeFocused();

    // an address another universe of mine already uses
    await address.fill("aryavarta");
    await page.getByRole("button", { name: "Save changes" }).click();
    await expect(
      page.getByText("This address is already used by another of your universes."),
    ).toBeVisible();

    const slug = `${universe.slug}-moved`;
    await address.fill(slug);
    await expect(page.getByText(`Your universe will be at /projects/${slug}.`)).toBeVisible();
    await page
      .getByRole("textbox", { name: "Description" })
      .fill("पहला अनुच्छेद।\n\nSecond paragraph.");
    const addGenre = page.getByRole("textbox", { name: "Add a genre" });
    await addGenre.fill("Myth");
    await addGenre.press("Enter");
    await addGenre.fill("epic");
    await addGenre.press("Enter");
    const genres = page.getByRole("list", { name: "Genres" });
    await expect(genres.getByRole("listitem")).toHaveCount(2);
    await page.getByRole("button", { name: "Remove genre epic" }).click();
    await expect(genres.getByRole("listitem")).toHaveCount(1);
    await page.getByRole("combobox", { name: "Default language" }).click();
    await page.getByRole("option", { name: "Hindi (hi)" }).click();
    await page.getByRole("button", { name: "Save changes" }).click();
    await expect(toast(page, "Changes saved")).toBeVisible();
    await expect(page).toHaveURL(new RegExp(`/projects/${slug}/settings/general$`));

    await gotoReady(page, `/projects/${slug}`);
    const main = page.getByRole("main");
    await expect(main.getByText("पहला अनुच्छेद।")).toBeVisible();
    await expect(main.getByText("Second paragraph.")).toBeVisible();
    await expect(main.getByText("myth")).toBeVisible();
    // the old address is gone
    await gotoReady(page, `/projects/${universe.slug}`);
    await expect(page.getByRole("heading", { level: 1, name: "Universe not found" })).toBeVisible();
  });

  asOwner("settings pages pass axe in every theme", async ({ page }) => {
    await openGeneral(page, "aryavarta");
    await expect(page.getByRole("region", { name: "Danger zone" })).toBeVisible();
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
    }
    await page.getByRole("link", { name: "Trash" }).first().click();
    await expect(page.getByRole("heading", { level: 2, name: "Trash" })).toBeVisible();
    await expect(page.getByText(/^Trash is empty\./)).toBeVisible();
    await expect(page.getByRole("link", { name: "Back to overview" })).toBeVisible();
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
    }
  });
});

asOwner.describe("settings at 360 × 740", () => {
  asOwner.skip(({ isMobile }) => !isMobile, "runs in the mobile project only");
  asOwner.use({ viewport: { width: 360, height: 740 } });

  asOwner("General and Trash fit", async ({ page }) => {
    await openGeneral(page, "aryavarta");
    await checkSmallScreen(page);
    await checkA11y(page);
    await gotoReady(page, "/projects/aryavarta/settings/trash");
    await expect(page.getByText(/^Trash is empty\./)).toBeVisible();
    await checkSmallScreen(page);
    await checkA11y(page);
  });

  asOwner(
    "a 60-character title fits the top bar; the account menu still works",
    async ({ page }) => {
      await gotoReady(page, "/");
      const title =
        `Long ${"monsoon chronicle ".repeat(4)}`.slice(0, 54) + uniqueTitle("").slice(-6);
      expect(title.length).toBe(60);
      const universe = await createUniverseViaApi(page, title);
      await gotoReady(page, `/projects/${universe.slug}`);
      const switcher = page.getByRole("button", { name: `Switch universe: ${title}` });
      await expect(switcher).toBeVisible();
      await expect(switcher).toHaveAttribute("title", title);
      await checkSmallScreen(page);
      await page.getByRole("button", { name: `${OWNER.displayName}, account menu` }).click();
      await expect(page.getByRole("menuitem", { name: "Profile" })).toBeVisible();
      await page.keyboard.press("Escape");
    },
  );
});
