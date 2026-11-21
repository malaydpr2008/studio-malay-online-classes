#!/usr/bin/env node
// schema.yml (manage.py spectacular, via `just schema`) -> src/schema.d.ts. Run via `just gen-client`.
// Output is deterministic (LF line endings, no timestamps) so the gate's client-fresh step fails on drift.
import { readFileSync, writeFileSync } from "node:fs";
import openapiTS, { astToString } from "openapi-typescript";

const input = new URL("../schema.yml", import.meta.url);
const output = new URL("../src/schema.d.ts", import.meta.url);

const raw = readFileSync(input, "utf8");
const normalised = raw.replace(/\r\n/g, "\n");
if (normalised !== raw) writeFileSync(input, normalised);

const ast = await openapiTS(input, { alphabetize: true });
const header = [
  "/**",
  " * GENERATED from packages/api-client/schema.yml by scripts/generate.mjs — do not edit.",
  " * Regenerate with `just gen-client`.",
  " */",
  "",
].join("\n");
writeFileSync(output, `${header}\n${astToString(ast)}`.replace(/\r\n/g, "\n"));
console.log("api-client: wrote src/schema.d.ts");
