"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { authenticate2fa, isNetworkFailure, isRateLimited } from "@/lib/auth";
import { COPY } from "../lib/copy";
import { cleanCode } from "../lib/format";
import { AuthCard, FormAlert } from "./AuthCard";
import { SignOutButton } from "./SignOutButton";

/** §2a: the code after the password; recovery codes work too (once each). */
export function CodeStep({
  onSignedIn,
  onSessionLost,
}: {
  onSignedIn: () => void;
  onSessionLost: () => void;
}) {
  const [recovery, setRecovery] = useState(false);
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const switched = useRef(false);

  useEffect(() => {
    if (switched.current) inputRef.current?.focus();
  }, [recovery]);

  const fail = (message: string) => {
    setError(message);
    inputRef.current?.focus();
    inputRef.current?.select();
  };

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    const code = recovery ? value.trim() : cleanCode(value);
    if (!code) return fail(COPY.wrongCode);
    setError(null);
    setPending(true);
    const result = await authenticate2fa(code);
    setPending(false);
    if (isNetworkFailure(result)) return fail(COPY.network);
    if (isRateLimited(result)) return fail(COPY.tooMany);
    if (result.status === 200 && result.isAuthenticated) return onSignedIn();
    // no pending sign-in any more (expired, or signed out elsewhere): start again
    if (result.status === 409 || (result.status === 401 && !result.pendingFlow))
      return onSessionLost();
    fail(COPY.wrongCode);
  };

  const inputId = recovery ? "mfa-recovery-code" : "mfa-code";
  return (
    <AuthCard title="Two-step sign-in">
      <p className="leading-normal">
        {recovery
          ? "Enter one of your recovery codes. Each code works once."
          : "Enter the 6-digit code from your authenticator app."}
      </p>
      <form method="post" onSubmit={onSubmit} className="flex flex-col gap-4">
        <div className="flex flex-col gap-2">
          <Label htmlFor={inputId}>{recovery ? "Recovery code" : "Code"}</Label>
          <Input
            key={inputId}
            id={inputId}
            ref={inputRef}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            required
            autoComplete={recovery ? "off" : "one-time-code"}
            inputMode={recovery ? "text" : "numeric"}
            maxLength={recovery ? undefined : 7}
            spellCheck={false}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? "mfa-code-error" : undefined}
            // eslint-disable-next-line jsx-a11y/no-autofocus -- the only field of the step
            autoFocus
            className="font-mono"
          />
        </div>
        <FormAlert id="mfa-code-error" message={error} />
        <Button type="submit">{pending ? "Verifying…" : "Verify"}</Button>
      </form>
      <Button
        type="button"
        variant="link"
        className="self-start px-0"
        onClick={() => {
          switched.current = true;
          setRecovery((r) => !r);
          setValue("");
          setError(null);
        }}
      >
        {recovery ? "Use authenticator code instead" : "Use a recovery code instead"}
      </Button>
      <SignOutButton />
    </AuthCard>
  );
}
