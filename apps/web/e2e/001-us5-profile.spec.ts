import { expect, type Page } from "@playwright/test";
import {
  checkA11y,
  checkSmallScreen,
  collectConsoleErrors,
  gotoReady,
  switchTheme,
  THEMES,
} from "./support/a11y";
import { signIn } from "./support/auth";
import { apiCall, signedInTest } from "./support/session";
import { freshCode } from "./support/totp";
import { OWNER, SECOND } from "./support/users";

// Slice 001 US5 "Profile and preferences" (spec.md US5 1–4; contracts/ui.md §5, §8).
// The theme test uses e2e-second (other specs only read with it) and puts Light back at the end;
// the recovery-code test uses e2e-owner (US1 never signs in with the owner's recovery codes).

const asOwner = signedInTest(OWNER, "us5-owner");
const asSecond = signedInTest(SECOND, "us5-second");

function toast(page: Page, text: string) {
  return page.locator("[data-sonner-toast]").filter({ hasText: text });
}

async function openMe(page: Page): Promise<void> {
  await gotoReady(page, "/me");
  await expect(page.getByRole("heading", { level: 1, name: "Your profile" })).toBeVisible();
}

asSecond.describe("theme", () => {
  asSecond.skip(({ isMobile }) => isMobile, "one run is enough: it changes the saved profile");

  asSecond(
    "Sepia applies at once and follows the account to a new browser (US5-1)",
    async ({ page, browser, baseURL }) => {
      try {
        await openMe(page);
        const sepia = page.getByRole("radiogroup", { name: "Theme" }).getByRole("radio", {
          name: "Sepia",
        });
        await sepia.click();
        await expect(page.locator("html")).toHaveAttribute("data-theme", "sepia");
        await expect(sepia).toBeChecked();
        await expect(toast(page, "Theme saved")).toBeVisible();

        // a brand-new browser (no localStorage) gets Sepia from the profile after signing in
        const fresh = await browser.newContext({
          baseURL,
          storageState: { cookies: [], origins: [] },
        });
        const other = await fresh.newPage();
        await signIn(other, SECOND);
        await expect(other.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();
        await expect(other.locator("html")).toHaveAttribute("data-theme", "sepia");
        await fresh.close();
      } finally {
        const reset = await apiCall(page, "PATCH", "/api/v1/me/", { preferred_theme: "light" });
        expect(reset.status).toBe(200);
      }
    },
  );
});

asOwner.describe("profile (desktop)", () => {
  asOwner.skip(({ isMobile }) => isMobile, "the 360-px run is below");

  asOwner("display name saves", async ({ page }) => {
    await openMe(page);
    const name = page.getByRole("textbox", { name: "Display name" });
    await name.fill("");
    await page.getByRole("button", { name: "Save profile" }).click();
    await expect(page.getByText("Enter a display name.")).toBeVisible();
    await expect(name).toBeFocused();
    await name.fill(OWNER.displayName);
    await page.getByRole("button", { name: "Save profile" }).click();
    await expect(toast(page, "Profile saved")).toBeVisible();
  });

  asOwner("an unknown time zone finds nothing; Asia/Kolkata saves (US5-2)", async ({ page }) => {
    const errors = collectConsoleErrors(page);
    await openMe(page);
    const trigger = page.getByRole("combobox", { name: /^Time zone/ });
    await trigger.click();
    const search = page.getByPlaceholder("Search time zones");
    await search.fill("Mars/Olympus");
    await expect(page.getByText("No time zone matches.")).toBeVisible();
    await checkA11y(page, { include: "[data-slot=popover-content]" });
    await search.fill("Asia/Kolk");
    await page.getByRole("option", { name: "Asia/Kolkata" }).click();
    await expect(trigger).toBeFocused();
    await expect(trigger).toContainText("Asia/Kolkata");
    await page.getByRole("button", { name: "Save time zone" }).click();
    await expect(toast(page, "Time zone saved")).toBeVisible();

    // the server refuses a zone it doesn't know (the picker can't offer one, so ask it directly)
    const bad = await apiCall(page, "PATCH", "/api/v1/me/", { timezone: "Mars/Olympus" });
    expect(bad.status).toBe(400);
    expect((bad.body as { fields: Record<string, unknown> }).fields).toHaveProperty("timezone");
    expect(errors.filter((e) => !/Failed to load resource/.test(e))).toEqual([]);
  });

  asOwner("editor settings check the font size and save (US5-3)", async ({ page }) => {
    await openMe(page);
    const size = page.getByRole("spinbutton", { name: "Font size (px)" });
    await size.fill("40");
    await page.getByRole("button", { name: "Save editor settings" }).click();
    await expect(page.getByText("Use a number from 14 to 28.")).toBeVisible();
    await expect(size).toBeFocused();
    await size.fill("18");
    await page.getByRole("spinbutton", { name: "Line spacing" }).fill("1.8");
    await page
      .getByRole("radiogroup", { name: "Page width" })
      .getByRole("radio", {
        name: "Wide",
      })
      .click();
    await page.getByRole("switch", { name: "Typewriter scrolling" }).click();
    await page.getByRole("combobox", { name: "Font" }).click();
    await page.getByRole("option", { name: "Noto Serif Devanagari" }).click();
    const preview = page.getByRole("figure", { name: "Editor preview" });
    await expect(preview.getByText("देवगढ़ में साँझ ढले मानसून पहुँचा।")).toBeVisible();
    await page.getByRole("button", { name: "Save editor settings" }).click();
    await expect(toast(page, "Editor saved")).toBeVisible();

    const me = await apiCall(page, "GET", "/api/v1/me/");
    expect((me.body as { editor_prefs: unknown }).editor_prefs).toMatchObject({
      font: "noto_serif_devanagari",
      font_size: 18,
      line_height: 1.8,
      page_width: "wide",
      typewriter_scroll: true,
    });
  });

  asOwner("recovery codes show after a code, and can be made anew (US5-4)", async ({ page }) => {
    asOwner.setTimeout(120_000); // a fresh TOTP code can take up to 30 s
    await openMe(page);
    const security = page.getByRole("region", { name: "Security" });
    await expect(security.getByText(/of 10 recovery codes left\./)).toBeVisible();
    await security.getByRole("button", { name: "Show recovery codes" }).click();
    const dialog = page.getByRole("dialog", { name: "Recovery codes" });
    const code = dialog.getByRole("textbox", { name: "Code from your authenticator app" });
    // a recent sign-in may still count as re-authenticated: then the list shows at once
    const list = dialog.getByRole("list", { name: "Recovery codes" });
    await expect(code.or(list)).toBeVisible();
    if (await code.isVisible()) {
      await code.fill("000000");
      await dialog.getByRole("button", { name: "Continue" }).click();
      await expect(
        dialog.getByText("That code didn't work. Check your app and try again."),
      ).toBeVisible();
      await checkA11y(page, { include: "[role=dialog]" });
      await code.fill(await freshCode(OWNER.totpSecret!));
      await dialog.getByRole("button", { name: "Continue" }).click();
    }
    await expect(list.getByRole("listitem").first()).toBeVisible();
    const before = await list.getByRole("listitem").allTextContents();
    await checkA11y(page, { include: "[role=dialog]" });
    await dialog.getByRole("button", { name: "Done" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(security.getByRole("button", { name: "Show recovery codes" })).toBeFocused();

    await security.getByRole("button", { name: "Make new recovery codes" }).click();
    const confirm = page.getByRole("alertdialog", { name: "Make new recovery codes?" });
    await expect(confirm).toContainText("Your old codes stop working.");
    await checkA11y(page, { include: "[role=alertdialog]" });
    await confirm.getByRole("button", { name: "Make new codes" }).click();
    const fresh = confirm.getByRole("list", { name: "Recovery codes" });
    await expect(fresh.getByRole("listitem")).toHaveCount(10);
    expect(await fresh.getByRole("listitem").allTextContents()).not.toEqual(before);
    await confirm.getByRole("button", { name: "Done" }).click();
    await expect(security.getByText("10 of 10 recovery codes left.")).toBeVisible();
  });

  asOwner("/me passes axe in every theme", async ({ page }) => {
    await openMe(page);
    await expect(page.getByRole("region", { name: "Security" })).toBeVisible();
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
    }
    await switchTheme(page, "light");
  });
});

asOwner.describe("profile at 360 × 740", () => {
  asOwner.skip(({ isMobile }) => !isMobile, "runs in the mobile project only");
  asOwner.use({ viewport: { width: 360, height: 740 } });

  asOwner("/me fits", async ({ page }) => {
    await openMe(page);
    await expect(page.getByText(/recovery codes left\./)).toBeVisible();
    await checkSmallScreen(page);
    await checkA11y(page);
  });
});
