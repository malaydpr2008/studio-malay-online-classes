import { defineConfig, devices } from "@playwright/test";

// E2E always runs against a running stack through Caddy: the dev stack (`just web-e2e`,
// default http://localhost:8180) or the gate's compose.ci.yml stack (E2E_BASE_URL).
const baseURL = process.env.E2E_BASE_URL ?? "http://localhost:8180";
const GATE = process.env.CI_GATE === "1";

export default defineConfig({
  testDir: "./e2e",
  globalSetup: "./e2e/global-setup.ts",
  timeout: GATE ? 120_000 : 60_000,
  expect: { timeout: GATE ? 20_000 : 10_000 },
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: { baseURL, trace: "retain-on-failure" },
  projects: [
    { name: "desktop-chromium", use: { ...devices["Desktop Chrome"] } },
    {
      name: "mobile-chromium",
      use: { ...devices["Pixel 7"], viewport: { width: 360, height: 780 } },
    },
  ],
});
