import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { describe, expect, it } from "vitest";

// docs/guides/03-frontend-playbook.md §2.1 step 5 (ADR-0014): shadcn's own colour classes, `dark:`
// variants and removed focus outlines must never reach a component. Our tokens win (docs/07 §5).
// Same file walk as tests/no-raw-hex.test.ts; Vitest runs from apps/web (pnpm --filter web test).
const SRC = resolve(process.cwd(), "src");

const BANNED = [
  "dark:",
  "bg-background",
  "text-foreground",
  "bg-popover",
  "text-popover-foreground",
  "bg-card",
  "text-card-foreground",
  "bg-muted",
  "bg-secondary",
  "text-secondary-foreground",
  "text-accent-foreground",
  "text-muted-foreground",
  "bg-primary",
  "text-primary-foreground",
  "bg-destructive",
  "text-destructive",
  "border-input",
  "border-border",
  "ring-ring",
  "border-ring",
  "bg-black",
  "text-white",
  "outline-none",
  "outline-hidden",
] as const;

// Whole-class match: preceded by start, space, quote, backtick or `:` (a variant such as `hover:`),
// followed by end, space, quote, backtick or `/` (an opacity such as `/90`). `dark:` is itself a variant
// prefix, so it must be followed directly by the utility it changes (`dark:bg-x` is caught; `xdark:` and
// a plain object key such as `dark: "Dark"` in ThemeSwitcher are not classes).
const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const PATTERNS = BANNED.map(
  (name) =>
    [
      name,
      new RegExp(
        `(?:^|[\\s"'\`:])${escape(name)}${name.endsWith(":") ? "(?=[^\\s\"'`])" : "(?=$|[\\s\"'`/])"}`,
      ),
    ] as const,
);

/** Banned class names found in one line of source. */
function bannedClasses(line: string): string[] {
  return PATTERNS.filter(([, re]) => re.test(line)).map(([name]) => name);
}

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.tsx$/.test(name) ? [path] : [];
  });
}

describe("matcher", () => {
  it.each([
    ['"bg-primary"', "bg-primary"],
    ["hover:bg-primary/90", "bg-primary"],
    ["`px-2 text-white`", "text-white"],
    ["'focus-visible:outline-none'", "outline-none"],
    ['"dark:bg-input/30 border"', "dark:"],
    ["dark:hover:bg-panel", "dark:"],
    ["[&_svg]:text-muted-foreground", "text-muted-foreground"],
    ["focus-visible:ring-ring/50", "ring-ring"],
    ["bg-black/50", "bg-black"],
  ])("flags %s", (line, name) => {
    expect(bannedClasses(line)).toContain(name);
  });

  it.each([
    '"bg-primary-x"',
    '"text-primary"',
    '"bg-paper text-primary border-subtle"',
    "bg-panel text-muted",
    "bg-accent hover:bg-accent/90 text-on-accent",
    "bg-conflict-error text-conflict-error bg-scrim/50",
    "focus-visible:outline-offset-[-2px]",
    "xbg-primary",
    "my-bg-muted-thing",
    '  dark: "Dark",',
  ])("allows %s", (line) => {
    expect(bannedClasses(line)).toEqual([]);
  });
});

it("no shadcn colour classes, dark: variants or removed outlines in components", () => {
  const offenders = files(SRC).flatMap((path) =>
    readFileSync(path, "utf8")
      .split("\n")
      .flatMap((line, i) =>
        bannedClasses(line).map((name) => `${relative(SRC, path)}:${i + 1} ${name}`),
      ),
  );
  expect(offenders).toEqual([]);
});
