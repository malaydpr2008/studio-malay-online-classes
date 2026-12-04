import { chromium, type FullConfig } from "@playwright/test";

// The dev server (`just web-e2e`) compiles each route on first request. Compiling while tests run in
// parallel makes Next.js reload open pages ("Fast Refresh had to perform a full reload") and briefly
// serve half-written manifests. So every route is opened once, one after another, before any test.
// Against a production build (the gate) this only costs a few page loads.
const ROUTES = [
  "/healthz",
  "/auth/login",
  "/auth/mfa",
  "/auth/reset",
  "/auth/reset?key=warm-up",
  "/",
  "/projects/warm-up",
  "/projects/warm-up/settings",
  "/projects/warm-up/settings/general",
  "/projects/warm-up/settings/trash",
  "/me",
];

export default async function globalSetup(config: FullConfig): Promise<void> {
  const baseURL = config.projects[0]?.use.baseURL;
  if (!baseURL) return;
  const browser = await chromium.launch();
  const page = await browser.newPage({ baseURL });
  try {
    for (const route of ROUTES) {
      const deadline = Date.now() + 180_000;
      for (;;) {
        try {
          const response = await page.goto(route, { waitUntil: "load", timeout: 120_000 });
          if (route === "/healthz") {
            if (response?.ok()) break;
          } else {
            await page
              .locator("html[data-hydrated]")
              .waitFor({ state: "attached", timeout: 60_000 });
            break;
          }
        } catch {
          // still compiling or reloading: try again
        }
        if (Date.now() > deadline) throw new Error(`warm-up: ${route} did not load`);
        await new Promise((resolve) => setTimeout(resolve, 1000));
      }
    }
  } finally {
    await browser.close();
  }
}
