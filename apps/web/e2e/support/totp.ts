import { createHash, createHmac } from "node:crypto";
import { closeSync, openSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

// RFC 6238 TOTP as the API checks it: SHA-1, 6 digits, 30 s, no tolerance window, and every code
// works only once per account. `freshCode()` hands out each 30-s window to one sign-in only, across
// all Playwright workers (a lock file per secret), so parallel tests never reuse a code.

const PERIOD = 30;
const DIGITS = 6;
const MIN_REMAINING_MS = 2000;

function base32Decode(input: string): Buffer {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  const clean = input.replace(/=+$/, "").replace(/\s+/g, "").toUpperCase();
  let bits = 0;
  let value = 0;
  const out: number[] = [];
  for (const char of clean) {
    const index = alphabet.indexOf(char);
    if (index < 0) throw new Error(`not base32: ${char}`);
    value = (value << 5) | index;
    bits += 5;
    if (bits >= 8) {
      out.push((value >>> (bits - 8)) & 0xff);
      bits -= 8;
    }
  }
  return Buffer.from(out);
}

/** HOTP(secret, counter) per RFC 4226 §5.3. */
export function hotp(secret: string, counter: number): string {
  const message = Buffer.alloc(8);
  message.writeBigUInt64BE(BigInt(counter));
  const digest = createHmac("sha1", base32Decode(secret)).update(message).digest();
  const offset = digest[digest.length - 1]! & 0x0f;
  const binary =
    ((digest[offset]! & 0x7f) << 24) |
    (digest[offset + 1]! << 16) |
    (digest[offset + 2]! << 8) |
    digest[offset + 3]!;
  return String(binary % 10 ** DIGITS).padStart(DIGITS, "0");
}

/** TOTP code for a time (ms since epoch). */
export function totp(secret: string, timeMs = Date.now()): string {
  return hotp(secret, Math.floor(timeMs / 1000 / PERIOD));
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function paths(secret: string) {
  const id = createHash("sha256").update(secret).digest("hex").slice(0, 16);
  const base = join(tmpdir(), `studio-e2e-totp-${id}`);
  return { lock: `${base}.lock`, state: `${base}.json` };
}

async function withLock<T>(lock: string, fn: () => Promise<T>): Promise<T> {
  for (;;) {
    try {
      closeSync(openSync(lock, "wx"));
      break;
    } catch {
      try {
        // a crashed worker's lock is stale after 2 minutes
        if (Date.now() - statSync(lock).mtimeMs > 120_000) rmSync(lock, { force: true });
      } catch {
        // gone already
      }
      await sleep(200);
    }
  }
  try {
    return await fn();
  } finally {
    rmSync(lock, { force: true });
  }
}

/**
 * A code nobody has used yet, with at least 2 s left in its window. Waits for the next window
 * when needed (at most ~30 s). Safe across parallel workers.
 */
export async function freshCode(secret: string): Promise<string> {
  const { lock, state } = paths(secret);
  return withLock(lock, async () => {
    let last: { counter: number; code: string } | null = null;
    try {
      last = JSON.parse(readFileSync(state, "utf8")) as { counter: number; code: string };
    } catch {
      last = null;
    }
    for (;;) {
      const now = Date.now();
      const counter = Math.floor(now / 1000 / PERIOD);
      const remaining = (counter + 1) * PERIOD * 1000 - now;
      const code = hotp(secret, counter);
      if (remaining >= MIN_REMAINING_MS && counter !== last?.counter && code !== last?.code) {
        writeFileSync(state, JSON.stringify({ counter, code }));
        return code;
      }
      await sleep(remaining + 100);
    }
  });
}
