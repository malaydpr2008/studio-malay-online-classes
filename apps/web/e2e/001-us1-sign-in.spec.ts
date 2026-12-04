import { expect, test, type Page } from "@playwright/test";
import {
  checkA11y,
  checkAtSmallScreen,
  checkSmallScreen,
  gotoReady,
  collectConsoleErrors,
  switchTheme,
  THEMES,
  presetTheme,
} from "./support/a11y";
import { signOutViaMenu, submitPassword } from "./support/auth";
import { freshCode, totp } from "./support/totp";
import { FRESH, OWNER, SECOND } from "./support/users";

// Slice 001 US1 "The owner signs in securely" (spec.md US1 scenarios 1–7; contracts/ui.md §1–§3, §8).
// Each account is used by one test only (TOTP codes work once per account), so the file runs with
// --workers=2. The seed (`seed_e2e`) resets accounts, two-step state and rate limits before a run.

/** Browser noise that is expected: the session check answers 401 while signed out. */
function unexpected(errors: string[]): string[] {
  return errors.filter(
    (e) => !/Failed to load resource: the server responded with a status of 4\d\d/.test(e),
  );
}

async function csrfHeaders(page: Page): Promise<Record<string, string>> {
  await page.request.get("/_allauth/browser/v1/config");
  const token = (await page.context().cookies()).find((c) => c.name === "csrftoken")?.value ?? "";
  return { "X-CSRFToken": token, "Content-Type": "application/json" };
}

test.describe("sign-in screens (desktop)", () => {
  test.skip(({ isMobile }) => isMobile, "accounts are shared; the 360-px run is below");

  test("sign-in page has no sign-up and passes axe in every theme (scenario 4)", async ({
    page,
  }) => {
    const errors = collectConsoleErrors(page);
    for (const theme of THEMES) {
      await presetTheme(page, theme);
      await gotoReady(page, "/auth/login");
      await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
      await expect(page.getByRole("heading", { name: "Sign in to Story Studio" })).toBeVisible();
      await expect(page.getByRole("textbox", { name: "Email" })).toBeFocused();
      await expect(page.getByRole("link", { name: "Forgot password?" })).toBeVisible();
      // Google is not configured in dev/CI: no button
      await expect(page.getByRole("button", { name: "Continue with Google" })).toHaveCount(0);
      await expect(page.getByText(/sign up|create account/i)).toHaveCount(0);
      await checkA11y(page);
    }
    // the sign-up API refuses (signups closed)
    const signup = await page.request.post("/_allauth/browser/v1/auth/signup", {
      headers: await csrfHeaders(page),
      data: { email: "someone-new@studio.test", password: "A-long-enough-password-1" },
    });
    expect(signup.status()).toBe(403);
    expect(unexpected(errors)).toEqual([]);
  });

  test("a studio page sends a signed-out visitor to sign in with next", async ({ page }) => {
    await gotoReady(page, "/?view=archived");
    await expect(page).toHaveURL(/\/auth\/login\?next=%2F%3Fview%3Darchived$/);
    await expect(page.getByRole("status").filter({ hasText: "Your session ended" })).toBeVisible();
    await gotoReady(page, "/auth/login?next=//evil.example");
    await expect(page.getByRole("heading", { name: "Sign in to Story Studio" })).toBeVisible();
  });

  test("owner signs in with password and code, sees the dashboard, signs out (scenarios 1, 7)", async ({
    page,
  }) => {
    const errors = collectConsoleErrors(page);
    await gotoReady(page, "/auth/login");
    await submitPassword(page, OWNER);
    await expect(page).toHaveURL(/\/auth\/mfa$/);
    await expect(page.getByRole("heading", { name: "Two-step sign-in" })).toBeVisible();
    await expect(page.getByRole("textbox", { name: "Code" })).toBeVisible();

    // code step and recovery mode pass axe in every theme
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
      await page.getByRole("button", { name: "Use a recovery code instead" }).click();
      await expect(page.getByRole("textbox", { name: "Recovery code" })).toBeFocused();
      await checkA11y(page);
      await page.getByRole("button", { name: "Use authenticator code instead" }).click();
      await expect(page.getByRole("textbox", { name: "Code" })).toBeFocused();
    }
    await switchTheme(page, "light");

    await page.getByRole("textbox", { name: "Code" }).fill(await freshCode(OWNER.totpSecret!));
    await page.getByRole("button", { name: "Verify" }).click();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();
    await expect(page.getByRole("banner")).toBeVisible();
    await expect(page.getByRole("button", { name: "Account menu" })).toContainText(
      OWNER.displayName,
    );
    const me = await page.request.get("/api/v1/me/");
    expect(await me.json()).toMatchObject({ email: OWNER.email, mfa_enabled: true });

    await signOutViaMenu(page);
    // the session is gone: studio pages and the API send you back
    await gotoReady(page, "/");
    await expect(page).toHaveURL(/\/auth\/login/);
    expect((await page.request.get("/api/v1/me/")).status()).toBe(401);
    expect(unexpected(errors)).toEqual([]);
  });

  test("a wrong code keeps you on the code step (scenario 3)", async ({ page }) => {
    await gotoReady(page, "/auth/login?next=%2F");
    await submitPassword(page, SECOND);
    await expect(page.getByRole("heading", { name: "Two-step sign-in" })).toBeVisible();
    const current = totp(SECOND.totpSecret!);
    const wrong = current === "000000" ? "111111" : "000000";
    await page.getByRole("textbox", { name: "Code" }).fill(wrong);
    await page.getByRole("button", { name: "Verify" }).click();
    await expect(
      page
        .getByRole("alert")
        .filter({ hasText: "That code didn't work. Check your app and try again." }),
    ).toBeVisible();
    await expect(page.getByRole("heading", { name: "Two-step sign-in" })).toBeVisible();
    await expect(page.getByRole("textbox", { name: "Code" })).toBeFocused();

    await page.getByRole("textbox", { name: "Code" }).fill(await freshCode(SECOND.totpSecret!));
    await page.getByRole("button", { name: "Verify" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();
  });

  test("first sign-in sets up two-step codes; a recovery code works once (scenarios 2, 3)", async ({
    page,
  }) => {
    test.slow(); // up to two TOTP windows
    const errors = collectConsoleErrors(page);
    await gotoReady(page, "/auth/login");
    await submitPassword(page, FRESH);
    await expect(page).toHaveURL(/\/auth\/mfa\?setup=1$/);
    await expect(page.getByRole("heading", { name: "Confirm your password" })).toBeVisible();

    // nothing else works until setup is done: the project API and every studio page
    const projects = await page.request.get("/api/v1/projects/");
    expect(projects.status()).toBe(403);
    expect(await projects.json()).toMatchObject({ code: "mfa_setup_required" });
    await gotoReady(page, "/");
    await expect(page).toHaveURL(/\/auth\/mfa\?setup=1$/);

    // Step 0: confirm the password
    const heading0 = page.getByRole("heading", { name: "Confirm your password" });
    await expect(heading0).toBeFocused();
    await checkAtSmallScreen(page);
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
    }
    await page.getByLabel("Password", { exact: true }).fill("not-the-password");
    await page.getByRole("button", { name: "Continue" }).click();
    await expect(
      page.getByRole("alert").filter({ hasText: "That password didn't work." }),
    ).toBeVisible();
    await page.getByLabel("Password", { exact: true }).fill(FRESH.password);
    await page.getByRole("button", { name: "Continue" }).click();

    // Step 1: QR code, key, first code
    await expect(page.getByRole("heading", { name: "Set up two-step sign-in" })).toBeFocused();
    await expect(
      page.getByRole("img", { name: "QR code for your authenticator app" }),
    ).toBeVisible();
    await expect(page.getByRole("button", { name: "Copy key" })).toBeVisible();
    await checkAtSmallScreen(page);
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
    }
    const secret = (await page.getByTestId("totp-key").innerText()).replace(/\s+/g, "");
    expect(secret).toMatch(/^[A-Z2-7]{16,}$/);
    await page.getByRole("textbox", { name: "6-digit code from the app" }).fill("12345");
    await page.getByRole("button", { name: "Confirm" }).click();
    await expect(
      page
        .getByRole("alert")
        .filter({ hasText: "That code didn't work. Check your app and try again." }),
    ).toBeVisible();
    await page
      .getByRole("textbox", { name: "6-digit code from the app" })
      .fill(await freshCode(secret));
    await page.getByRole("button", { name: "Confirm" }).click();

    // Step 2: recovery codes, shown once
    await expect(page.getByRole("heading", { name: "Save your recovery codes" })).toBeFocused();
    const list = page.getByRole("list", { name: "Recovery codes" });
    await expect(list.getByRole("listitem")).toHaveCount(10);
    const codes = await list.getByRole("listitem").allInnerTexts();
    await expect(page.getByRole("button", { name: "Download" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Copy all" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
    await checkAtSmallScreen(page);
    for (const theme of THEMES) {
      await switchTheme(page, theme);
      await checkA11y(page);
    }
    await switchTheme(page, "light");
    await page.getByRole("button", { name: "Continue" }).click();
    await expect(page.getByText("Tick the box to confirm you saved the codes.")).toBeVisible();
    const box = page.getByRole("checkbox", { name: "I have saved my recovery codes" });
    await expect(box).toBeFocused();
    await box.check();
    await page.getByRole("button", { name: "Continue" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();
    expect((await page.request.get("/api/v1/projects/")).status()).toBe(200);

    // a recovery code signs in once …
    await signOutViaMenu(page);
    await submitPassword(page, FRESH);
    await expect(page.getByRole("heading", { name: "Two-step sign-in" })).toBeVisible();
    await page.getByRole("button", { name: "Use a recovery code instead" }).click();
    await page.getByRole("textbox", { name: "Recovery code" }).fill(codes[0]!);
    await page.getByRole("button", { name: "Verify" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();

    // … and never again
    await signOutViaMenu(page);
    await submitPassword(page, FRESH);
    await page.getByRole("button", { name: "Use a recovery code instead" }).click();
    await page.getByRole("textbox", { name: "Recovery code" }).fill(codes[0]!);
    await page.getByRole("button", { name: "Verify" }).click();
    await expect(
      page
        .getByRole("alert")
        .filter({ hasText: "That code didn't work. Check your app and try again." }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/auth\/login$/);
    expect(unexpected(errors)).toEqual([]);
  });

  test("password reset answers the same for known and unknown emails (scenario 5)", async ({
    page,
  }) => {
    for (const theme of THEMES) {
      await presetTheme(page, theme);
      await gotoReady(page, "/auth/reset");
      await expect(page.getByRole("heading", { name: "Reset your password" })).toBeVisible();
      await checkA11y(page);
    }
    for (const email of [OWNER.email, "nobody-here@studio.test"]) {
      await gotoReady(page, "/auth/reset");
      await page.getByRole("textbox", { name: "Email" }).fill(email);
      await page.getByRole("button", { name: "Send reset link" }).click();
      const status = page.getByRole("status").filter({ hasText: "If an account uses this email" });
      await expect(status).toHaveText(
        "If an account uses this email, a reset link is on its way. Check your inbox.",
      );
      await expect(status).toBeFocused();
      await expect(page.getByRole("button", { name: "Send reset link" })).toHaveCount(0);
    }
    await checkA11y(page);
  });

  test("reset link: a bad key is refused; the new-password form works", async ({ page }) => {
    await gotoReady(page, "/auth/reset?key=not-a-real-key");
    await expect(
      page.getByRole("alert").filter({ hasText: "This reset link is invalid or has expired." }),
    ).toBeVisible();
    await expect(page.getByRole("link", { name: "Request a new link" })).toBeVisible();

    // A valid key needs the reset email (Mailpit); the form itself is checked with allauth's
    // answers stubbed, so no real password changes while other tests sign in.
    await page.route("**/_allauth/browser/v1/auth/password/reset", async (route) => {
      if (route.request().method() === "GET")
        return route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ status: 200, data: { user: { id: "x", display: "x" } } }),
        });
      return route.fulfill({
        status: 401,
        contentType: "application/json",
        body: JSON.stringify({
          status: 401,
          data: { flows: [{ id: "login" }] },
          meta: { is_authenticated: false },
        }),
      });
    });
    for (const theme of THEMES) {
      await presetTheme(page, theme);
      await gotoReady(page, "/auth/reset?key=stubbed-key");
      await expect(page.getByRole("heading", { name: "Choose a new password" })).toBeVisible();
      await checkA11y(page);
    }
    await page.getByLabel("New password", { exact: true }).fill("Brand-new-password-1234");
    await page.getByLabel("Confirm new password").fill("Something-else-1234");
    await page.getByRole("button", { name: "Save new password" }).click();
    await expect(page.getByText("The passwords don't match.")).toBeVisible();
    await page.getByLabel("Confirm new password").fill("Brand-new-password-1234");
    await page.getByRole("button", { name: "Save new password" }).click();
    await expect(page).toHaveURL(/\/auth\/login\?reset=1$/);
    await expect(
      page
        .getByRole("status")
        .filter({ hasText: "Password changed. Sign in with your new password." }),
    ).toBeVisible();
  });

  test("the 11th wrong password is refused with 429 (scenario 6)", async ({ page }) => {
    // an address without an account: the limit counts per email, so no real account is locked
    // a new address each run: the counter never depends on an earlier run or on the seed
    const victim = {
      email: `e2e-throttle-${Date.now()}@studio.test`,
      password: "wrong-password-1",
    };
    await gotoReady(page, "/auth/login");
    for (let attempt = 1; attempt <= 11; attempt++) {
      const answer = page.waitForResponse("**/_allauth/browser/v1/auth/login");
      await submitPassword(page, victim);
      const response = await answer;
      if (attempt <= 10) {
        expect(response.status()).toBe(400);
        await expect(
          page.getByRole("alert").filter({ hasText: "Email or password is wrong." }),
        ).toBeVisible();
      } else {
        expect(response.status()).toBe(429);
        await expect(
          page.getByRole("alert").filter({ hasText: "Too many attempts. Try again later." }),
        ).toBeVisible();
      }
    }
    await expect(page.getByLabel("Password", { exact: true })).toBeFocused();
  });
});

test.describe("sign-in screens at 360 × 740", () => {
  test.skip(({ isMobile }) => !isMobile, "runs in the mobile project only");
  test.use({ viewport: { width: 360, height: 740 } });

  test("login, code step and reset fit without horizontal scroll, with 44-px targets", async ({
    page,
  }) => {
    await gotoReady(page, "/auth/login");
    await expect(page.getByRole("heading", { name: "Sign in to Story Studio" })).toBeVisible();
    await checkSmallScreen(page);
    await checkA11y(page);

    await gotoReady(page, "/auth/reset");
    await expect(page.getByRole("heading", { name: "Reset your password" })).toBeVisible();
    await checkSmallScreen(page);
    await checkA11y(page);

    // password only (no code used): the code step
    await gotoReady(page, "/auth/login");
    await submitPassword(page, OWNER);
    await expect(page.getByRole("heading", { name: "Two-step sign-in" })).toBeVisible();
    await checkSmallScreen(page);
    await checkA11y(page);
  });
});
