import { expect, type Page } from "@playwright/test";
import { gotoReady, waitHydrated } from "./a11y";
import { freshCode } from "./totp";
import type { E2EUser } from "./users";

/** Email + password on /auth/login (the page must be open). */
export async function submitPassword(page: Page, user: Pick<E2EUser, "email" | "password">) {
  await waitHydrated(page);
  await page.getByRole("textbox", { name: "Email" }).fill(user.email);
  await page.getByLabel("Password", { exact: true }).fill(user.password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

/** Full sign-in with password and a fresh TOTP code; ends on `next` (default the dashboard). */
export async function signIn(page: Page, user: E2EUser, next = "/") {
  if (!user.totpSecret) throw new Error(`${user.email} has no authenticator`);
  await gotoReady(
    page,
    next === "/" ? "/auth/login" : `/auth/login?next=${encodeURIComponent(next)}`,
  );
  await submitPassword(page, user);
  await expect(page.getByRole("heading", { name: "Two-step sign-in" })).toBeVisible();
  await page.getByRole("textbox", { name: "Code" }).fill(await freshCode(user.totpSecret));
  await page.getByRole("button", { name: "Verify" }).click();
}

/** Sign out through the account menu. */
export async function signOutViaMenu(page: Page) {
  await page.getByRole("button", { name: "Account menu" }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/auth\/login$/);
  await waitHydrated(page);
}
