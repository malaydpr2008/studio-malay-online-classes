#!/usr/bin/env node
// OpenAPI documents -> TypeScript types. Run via `just gen-client` (and the gate's client-fresh step).
//   schema.yml (manage.py spectacular)          -> src/schema.d.ts  (our DRF API; Prettier-ignored)
//   auth.json  (manage.py export_auth_schema)   -> src/auth.d.ts    (allauth headless, research R2;
//                                                  Prettier-formatted with the repo config, so the
//                                                  gate's web-format check passes as written)
// Output is deterministic (LF line endings, no timestamps) so the gate's client-fresh step fails on drift.
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";
import * as prettier from "prettier";

const SPECS = [
  { input: "../schema.yml", output: "../src/schema.d.ts", format: false },
  { input: "../auth.json", output: "../src/auth.d.ts", format: true },
];

for (const { input, output, format } of SPECS) {
  const inputUrl = new URL(input, import.meta.url);
  const outputUrl = new URL(output, import.meta.url);
  // Normalise line endings of the input too (spectacular writes CRLF on Windows).
  const raw = readFileSync(inputUrl, "utf8");
  const normalised = raw.replace(/\r\n/g, "\n");
  if (normalised !== raw) writeFileSync(inputUrl, normalised);

  const ast = await openapiTS(inputUrl, { alphabetize: true });
  const header = [
    "/**",
    ` * GENERATED from packages/api-client/${input.slice(3)} by scripts/generate.mjs — do not edit.`,
    " * Regenerate with `just gen-client`.",
    " */",
    "",
  ].join("\n");
  let text = `${header}\n${astToString(ast)}`.replace(/\r\n/g, "\n");
  if (format) {
    const filepath = fileURLToPath(outputUrl);
    const config = (await prettier.resolveConfig(filepath)) ?? {};
    text = await prettier.format(text, { ...config, filepath });
  }
  writeFileSync(outputUrl, text);
  console.log(`api-client: wrote ${output.slice(3)}`);
}
