import { ThemeSwitcher } from "@/components/ui/ThemeSwitcher";
import { getApiHealth } from "@/lib/health";

// Rendered per request: the API is not running while `next build` runs.
export const dynamic = "force-dynamic";

export default async function HomePage() {
  const health = await getApiHealth();
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-6 px-4 py-16">
      <h1 className="font-serif text-4xl">Story Studio</h1>
      <p className="text-muted">
        Private studio for story universes. Nothing to write yet — the
        foundation is being built.
      </p>
      <section
        aria-labelledby="status-heading"
        className="rounded border border-subtle bg-paper p-4"
      >
        <h2 id="status-heading" className="text-lg font-semibold">
          System status
        </h2>
        <p data-testid="api-status">
          API:{" "}
          <span
            className={
              health.ok ? "text-status-finalized" : "text-conflict-error"
            }
          >
            {health.label}
          </span>
          {health.version ? (
            <span className="text-muted"> · {health.version}</span>
          ) : null}
        </p>
      </section>
      <ThemeSwitcher />
    </main>
  );
}
