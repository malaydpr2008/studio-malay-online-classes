/** TOTP key shown in groups of 4 ("ABCD EFGH …"); "Copy key" copies it without spaces. */
export function groupKey(secret: string): string {
  return (
    secret
      .replace(/\s+/g, "")
      .match(/.{1,4}/g)
      ?.join(" ") ?? ""
  );
}

/** The code field allows spaces ("123 456"); they are stripped before sending. */
export function cleanCode(value: string): string {
  return value.replace(/\s+/g, "");
}

/** Contents of story-studio-recovery-codes.txt: one code per line. */
export function recoveryCodesText(codes: readonly string[]): string {
  return codes.join("\n") + "\n";
}

export const RECOVERY_CODES_FILENAME = "story-studio-recovery-codes.txt";
