"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import {
  checkResetKey,
  isNetworkFailure,
  isRateLimited,
  requestPasswordReset,
  resetPassword,
} from "@/lib/auth";
import { mfaPath } from "@/lib/redirects";
import { COPY } from "../lib/copy";
import { AuthCard, FormAlert } from "./AuthCard";

const linkClass =
  "inline-flex min-h-11 items-center self-start text-sm text-accent underline-offset-4 hover:underline lg:min-h-9";

/** /auth/reset (contracts/ui.md §3): request a link, or set a new password with `?key=`. */
export function ResetFlow() {
  const key = useSearchParams().get("key");
  return key ? <SetPassword resetKey={key} /> : <RequestReset />;
}

function RequestReset() {
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const statusRef = useRef<HTMLParagraphElement>(null);
  const {
    register,
    handleSubmit,
    formState: { isSubmitting },
  } = useForm<{ email: string }>({ defaultValues: { email: "" } });

  useEffect(() => {
    if (sent) statusRef.current?.focus();
  }, [sent]);

  const onSubmit = handleSubmit(async ({ email }) => {
    setError(null);
    const result = await requestPasswordReset(email.trim());
    if (isNetworkFailure(result)) return setError(COPY.network);
    if (isRateLimited(result)) return setError(COPY.tooMany);
    // same answer for known and unknown emails, and for a refused address (no account fishing)
    setSent(true);
  });

  return (
    <AuthCard title="Reset your password">
      {sent ? (
        <p ref={statusRef} tabIndex={-1} role="status" className="leading-normal">
          {COPY.resetSent}
        </p>
      ) : (
        <form method="post" onSubmit={onSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="reset-email">Email</Label>
            <Input
              id="reset-email"
              type="email"
              autoComplete="username"
              required
              // eslint-disable-next-line jsx-a11y/no-autofocus -- contracts/ui.md §3 Focus: first field
              autoFocus
              {...register("email", { required: true })}
            />
          </div>
          <FormAlert message={error} />
          <Button type="submit">{isSubmitting ? "Sending…" : "Send reset link"}</Button>
        </form>
      )}
      <Link href="/auth/login" className={linkClass}>
        Back to sign in
      </Link>
    </AuthCard>
  );
}

type KeyState = "checking" | "valid" | "invalid" | "failed";

function SetPassword({ resetKey }: { resetKey: string }) {
  const router = useRouter();
  const [keyState, setKeyState] = useState<KeyState>("checking");
  const [error, setError] = useState<string | null>(null);
  const [mismatch, setMismatch] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const passwordRef = useRef<HTMLInputElement | null>(null);
  const confirmRef = useRef<HTMLInputElement | null>(null);
  const {
    register,
    handleSubmit,
    formState: { isSubmitting },
  } = useForm<{ password: string; confirm: string }>({
    defaultValues: { password: "", confirm: "" },
  });

  useEffect(() => {
    let alive = true;
    void checkResetKey(resetKey).then((result) => {
      if (!alive) return;
      if (isNetworkFailure(result)) setKeyState("failed");
      else setKeyState(result.status === 200 ? "valid" : "invalid");
    });
    return () => {
      alive = false;
    };
  }, [resetKey]);

  useEffect(() => {
    if (keyState === "valid") passwordRef.current?.focus();
  }, [keyState]);

  const submit = async ({ password, confirm }: { password: string; confirm: string }) => {
    setError(null);
    setMismatch(null);
    setPasswordError(null);
    if (password !== confirm) {
      setMismatch(COPY.passwordsDiffer);
      confirmRef.current?.focus();
      return;
    }
    const result = await resetPassword(resetKey, password);
    if (isNetworkFailure(result)) return setError(COPY.network);
    if (isRateLimited(result)) return setError(COPY.tooMany);
    if (result.pendingFlow === "mfa_authenticate") {
      router.replace(mfaPath(null));
      return;
    }
    if (result.status === 200 || result.status === 401) {
      router.replace("/auth/login?reset=1");
      return;
    }
    const keyError = result.errors.find((e) => e.param === "key");
    if (keyError) return setKeyState("invalid");
    const fieldErr = result.errors.find((e) => e.param === "password");
    if (fieldErr) {
      setPasswordError(fieldErr.message);
      passwordRef.current?.focus();
      return;
    }
    setError(result.errors[0]?.message ?? COPY.somethingWrong);
  };

  if (keyState === "checking")
    return (
      <AuthCard title="Choose a new password">
        <div aria-busy="true" className="flex flex-col gap-3">
          <span className="sr-only">Loading</span>
          <Skeleton className="h-11 w-full" />
          <Skeleton className="h-11 w-full" />
        </div>
      </AuthCard>
    );

  if (keyState === "invalid" || keyState === "failed")
    return (
      <AuthCard title="Choose a new password">
        <p role="alert" className="leading-normal">
          {keyState === "invalid" ? COPY.resetInvalid : COPY.network}
        </p>
        <Link href="/auth/reset" className={linkClass}>
          Request a new link
        </Link>
      </AuthCard>
    );

  const { ref: pwRef, ...pwField } = register("password", { required: true });
  const { ref: cfRef, ...cfField } = register("confirm", { required: true });
  return (
    <AuthCard title="Choose a new password">
      <form
        method="post"
        onSubmit={(e) => void handleSubmit(submit)(e)}
        className="flex flex-col gap-4"
      >
        <div className="flex flex-col gap-2">
          <Label htmlFor="new-password">New password</Label>
          <Input
            id="new-password"
            type="password"
            autoComplete="new-password"
            required
            aria-invalid={passwordError ? true : undefined}
            aria-describedby={passwordError ? "new-password-error" : undefined}
            {...pwField}
            ref={(el) => {
              pwRef(el);
              passwordRef.current = el;
            }}
          />
          {passwordError ? (
            <p id="new-password-error" className="text-sm text-conflict-error">
              {passwordError}
            </p>
          ) : null}
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="confirm-password">Confirm new password</Label>
          <Input
            id="confirm-password"
            type="password"
            autoComplete="new-password"
            required
            aria-invalid={mismatch ? true : undefined}
            aria-describedby={mismatch ? "confirm-password-error" : undefined}
            {...cfField}
            ref={(el) => {
              cfRef(el);
              confirmRef.current = el;
            }}
          />
          {mismatch ? (
            <p id="confirm-password-error" className="text-sm text-conflict-error">
              {mismatch}
            </p>
          ) : null}
        </div>
        <FormAlert message={error} />
        <Button type="submit">{isSubmitting ? "Saving…" : "Save new password"}</Button>
      </form>
    </AuthCard>
  );
}
