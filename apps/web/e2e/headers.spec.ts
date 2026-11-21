import { expect, test } from "@playwright/test";

// FR-010 / FR-014: production router headers. Only meaningful behind Caddyfile.prod (the gate's
// compose.ci.yml stack); the dev router has no CSP, so these tests skip there.
test.describe("production router", () => {
  test.skip(
    !process.env.CI_GATE,
    "Caddyfile.prod headers are checked in the gate (compose.ci.yml)",
  );

  test("documents carry a strict CSP and security headers", async ({ request }) => {
    const response = await request.get("/");
    const headers = response.headers();
    const csp = headers["content-security-policy"] ?? "";
    expect(csp).toContain("default-src 'self'");
    expect(csp).toContain("object-src 'none'");
    expect(csp).toContain("frame-ancestors 'none'");
    expect(csp).not.toContain("unsafe-eval");
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["referrer-policy"]).toBe("strict-origin-when-cross-origin");
    expect(headers["x-frame-options"]).toBe("DENY");
    expect(headers["server"]).toBeUndefined();
  });

  test("the API is never cached by shared caches", async ({ request }) => {
    const response = await request.get("/api/v1/health/");
    expect(response.headers()["cache-control"]).toContain("no-store");
  });

  test("request bodies over 50 MB are refused (below Cloudflare's 100 MB)", async ({ request }) => {
    const response = await request.post("/api/v1/health/", {
      data: Buffer.alloc(51 * 1024 * 1024),
      headers: { "content-type": "application/octet-stream" },
    });
    expect(response.status()).toBe(413);
  });

  test("auth responses are never cached by shared caches", async ({ request }) => {
    const response = await request.get("/_allauth/browser/v1/config");
    expect(response.headers()["cache-control"]).toContain("no-store");
  });

  test("internal media is unreachable from outside", async ({ request }) => {
    const response = await request.get("/internal-media/any/file.png");
    expect(response.status()).toBe(404);
  });
});
