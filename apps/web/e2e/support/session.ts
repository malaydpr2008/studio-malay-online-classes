import { tmpdir } from "node:os";
import { join } from "node:path";
import { expect, test as base, type Page } from "@playwright/test";
import { signIn } from "./auth";
import type { E2EUser } from "./users";

/**
 * A `test` whose pages start signed in as `user`: one real sign-in per worker (lazily, so skipped
 * tests never sign in), saved as storage state and reused by every test of that worker.
 */
export function signedInTest(user: E2EUser, tag: string) {
  return base.extend<object, { userState: string }>({
    userState: [
      async ({ browser }, provide, workerInfo) => {
        const file = join(
          tmpdir(),
          `studio-e2e-${tag}-${workerInfo.project.name}-${workerInfo.workerIndex}.json`,
        );
        const context = await browser.newContext({
          baseURL: String(workerInfo.project.use.baseURL),
        });
        const page = await context.newPage();
        await signIn(page, user);
        await expect(page.getByRole("heading", { level: 1, name: "Universes" })).toBeVisible();
        await context.storageState({ path: file });
        await context.close();
        await provide(file);
      },
      { scope: "worker" },
    ],
    storageState: async ({ userState }, provide) => provide(userState),
  });
}

export type ApiResult = { status: number; body: unknown };

/**
 * Calls the API from inside the page (same origin, session cookie, `X-CSRFToken`), for test setup
 * only: the screens under test are always driven through the UI.
 */
export async function apiCall(
  page: Page,
  method: string,
  path: string,
  body?: unknown,
): Promise<ApiResult> {
  return page.evaluate(
    async ({ method, path, body }) => {
      const csrf = /(?:^|; )csrftoken=([^;]*)/.exec(document.cookie)?.[1] ?? "";
      const response = await fetch(path, {
        method,
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": decodeURIComponent(csrf) },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      const text = await response.text();
      return { status: response.status, body: text ? (JSON.parse(text) as unknown) : null };
    },
    { method, path, body },
  );
}

export type SeedUniverse = { id: string; slug: string; title: string; revision: number };

/** Creates a universe for the signed-in user (the page must be on a studio page). */
export async function createUniverseViaApi(
  page: Page,
  title: string,
  extra: Record<string, unknown> = {},
): Promise<SeedUniverse> {
  const result = await apiCall(page, "POST", "/api/v1/projects/", { title, ...extra });
  expect(result.status, JSON.stringify(result.body)).toBe(201);
  return result.body as SeedUniverse;
}

/** A title no other test uses (workers share the seeded owner). */
export function uniqueTitle(prefix: string): string {
  return `${prefix} ${Date.now().toString(36)}${Math.floor(Math.random() * 1e4)}`;
}
