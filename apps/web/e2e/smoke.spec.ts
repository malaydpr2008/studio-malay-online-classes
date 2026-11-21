import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// Spec US1 + US6 + FR-014: the studio shell renders in every theme, accessibly, and reaches the API.
for (const theme of ["light", "sepia", "dark"] as const) {
  test(`home page in ${theme} theme passes axe`, async ({ page }) => {
    await page.addInitScript(
      (t) => localStorage.setItem("studio-theme", t),
      theme,
    );
    await page.goto("/");
    await expect(
      page.getByRole("heading", { level: 1, name: "Story Studio" }),
    ).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    await expect(page.getByTestId("api-status")).toContainText("ok");
    const results = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(results.violations).toEqual([]);
  });
}

test("theme choice is kept across reloads", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Sepia" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "sepia");
});

test("web and API health answer through the router", async ({ request }) => {
  const web = await request.get("/healthz");
  expect(web.status()).toBe(200);
  expect(await web.json()).toEqual({ status: "ok" });
  const api = await request.get("/api/v1/health/");
  expect(api.status()).toBe(200);
  expect(await api.json()).toMatchObject({
    status: "ok",
    checks: { database: "ok", redis: "ok" },
  });
});
