import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { expect, it } from "vitest";

// docs/07 §5: zero raw colours in components — only the token files may hold hex values.
// Vitest runs from apps/web (pnpm --filter web test); jsdom makes import.meta.url an http URL.
const SRC = resolve(process.cwd(), "src");
const ALLOWED = new Set(["styles/tokens.css", "styles/tokens.ts"]);
const HEX = /#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?\b/;

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory()
      ? files(path)
      : /\.(ts|tsx|css)$/.test(name)
        ? [path]
        : [];
  });
}

it("no raw hex colours outside the token files", () => {
  const offenders = files(SRC)
    .filter((path) => !ALLOWED.has(relative(SRC, path)))
    .flatMap((path) =>
      readFileSync(path, "utf8")
        .split("\n")
        .map((line, i) => ({ line, at: `${relative(SRC, path)}:${i + 1}` }))
        .filter(({ line }) => HEX.test(line))
        .map(({ at }) => at),
    );
  expect(offenders).toEqual([]);
});
