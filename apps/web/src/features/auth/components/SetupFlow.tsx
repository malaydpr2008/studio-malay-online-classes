"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { renderSVG } from "uqr";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { ErrorState } from "@/components/ui/ErrorState";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import {
  activateTotp,
  authFailure,
  getRecoveryCodes,
  getSession,
  isNetworkFailure,
  isRateLimited,
  needsReauthentication,
  reauthenticate,
  recentlyReauthenticated,
  startTotpSetup,
} from "@/lib/auth";
import { QR_COLORS } from "@/styles/tokens";
import { COPY } from "../lib/copy";
import { cleanCode, groupKey, RECOVERY_CODES_FILENAME, recoveryCodesText } from "../lib/format";
import { AuthCard, FormAlert, FormStatus } from "./AuthCard";
import { PasswordInput } from "./PasswordInput";
import { SignOutButton } from "./SignOutButton";

type Step =
  | { name: "checking" }
  | { name: "failed"; retry: () => void; error: unknown }
  | { name: "confirm"; then: "scan" | "codes"; again: boolean }
  | { name: "scan" }
  | { name: "codes" };

/**
 * §2b first-time setup: step 0 "Confirm your password" (only when allauth needs it), step 1 QR +
 * first code, step 2 recovery codes. Cannot be skipped (Clarification Q1).
 */
export function SetupFlow({ onDone }: { onDone: () => void }) {
  const [step, setStep] = useState<Step>({ name: "checking" });
  const [secret, setSecret] = useState<{ secret: string; url: string } | null>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);

  // focus the step's h1 on load and on every step change (§2b Focus)
  useEffect(() => {
    headingRef.current?.focus();
  }, [step.name]);

  const begin = useCallback(async () => {
    setStep({ name: "checking" });
    const session = await getSession();
    if (isNetworkFailure(session) || session.status !== 200) {
      setStep({ name: "failed", retry: () => void begin(), error: authFailure(session) });
      return;
    }
    setStep(
      recentlyReauthenticated(session)
        ? { name: "scan" }
        : { name: "confirm", then: "scan", again: false },
    );
  }, []);

  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void begin();
  }, [begin]);

  const askPassword = (then: "scan" | "codes") => setStep({ name: "confirm", then, again: true });

  switch (step.name) {
    case "checking":
      return (
        <AuthCard ref={headingRef} title="Set up two-step sign-in">
          <SetupSkeleton />
        </AuthCard>
      );
    case "failed":
      return (
        <AuthCard ref={headingRef} title="Set up two-step sign-in">
          <ErrorState error={step.error} onRetry={step.retry} />
          <SignOutButton />
        </AuthCard>
      );
    case "confirm":
      return (
        <ConfirmPasswordStep
          headingRef={headingRef}
          again={step.again}
          onConfirmed={() => setStep(step.then === "scan" ? { name: "scan" } : { name: "codes" })}
        />
      );
    case "scan":
      return (
        <ScanStep
          headingRef={headingRef}
          secret={secret}
          setSecret={setSecret}
          onReauth={() => askPassword("scan")}
          onActivated={() => setStep({ name: "codes" })}
        />
      );
    case "codes":
      return (
        <RecoveryCodesStep
          headingRef={headingRef}
          onReauth={() => askPassword("codes")}
          onDone={onDone}
        />
      );
  }
}

function SetupSkeleton() {
  return (
    <div aria-busy="true" className="flex flex-col gap-3">
      <span className="sr-only">Loading</span>
      <Skeleton className="size-48" />
      <Skeleton className="h-4 w-3/4" />
      <Skeleton className="h-4 w-1/2" />
    </div>
  );
}

type HeadingRef = React.RefObject<HTMLHeadingElement | null>;

/** Step 0 (contracts/ui.md §2b). */
function ConfirmPasswordStep({
  headingRef,
  again,
  onConfirmed,
}: {
  headingRef: HeadingRef;
  again: boolean;
  onConfirmed: () => void;
}) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const fail = (message: string) => {
    setError(message);
    inputRef.current?.focus();
    inputRef.current?.select();
  };

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!password) return fail(COPY.wrongPassword);
    setError(null);
    setPending(true);
    const result = await reauthenticate(password);
    setPending(false);
    if (isNetworkFailure(result)) return fail(COPY.network);
    if (isRateLimited(result)) return fail(COPY.tooMany);
    if (result.status === 200) return onConfirmed();
    fail(COPY.wrongPassword);
  };

  return (
    <AuthCard ref={headingRef} title="Confirm your password">
      {again ? <FormStatus message={COPY.confirmAgain} /> : null}
      <p className="leading-normal">
        For your safety, enter your password again before setting up two-step sign-in.
      </p>
      <form method="post" onSubmit={onSubmit} className="flex flex-col gap-4">
        <div className="flex flex-col gap-2">
          <Label htmlFor="reauth-password">Password</Label>
          <PasswordInput
            id="reauth-password"
            ref={inputRef}
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? "reauth-error" : undefined}
          />
        </div>
        <FormAlert id="reauth-error" message={error} />
        <Button type="submit">{pending ? "Checking…" : "Continue"}</Button>
      </form>
      <SignOutButton />
    </AuthCard>
  );
}

/** Step 1 of 2: QR code, key, first code. */
function ScanStep({
  headingRef,
  secret,
  setSecret,
  onReauth,
  onActivated,
}: {
  headingRef: HeadingRef;
  secret: { secret: string; url: string } | null;
  setSecret: (s: { secret: string; url: string }) => void;
  onReauth: () => void;
  onActivated: () => void;
}) {
  const [loadError, setLoadError] = useState<unknown>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const codeRef = useRef<HTMLInputElement>(null);

  // A new secret is made only when none is shown yet: allauth makes a new one on every GET, and
  // keeps the last one in the session for the activation.
  const callbacks = useRef({ setSecret, onActivated });
  useEffect(() => {
    callbacks.current = { setSecret, onActivated };
  });
  const load = useCallback(async () => {
    setLoadError(null);
    const result = await startTotpSetup();
    if (result.kind === "secret")
      callbacks.current.setSecret({ secret: result.secret, url: result.url });
    else if (result.kind === "active") callbacks.current.onActivated();
    else setLoadError(authFailure(result.result));
  }, []);

  // once per mount (also under StrictMode's double effects): two GETs would race for the secret
  const started = useRef(false);
  useEffect(() => {
    if (secret || started.current) return;
    started.current = true;
    void load();
  }, [secret, load]);

  const fail = (message: string) => {
    setError(message);
    codeRef.current?.focus();
    codeRef.current?.select();
  };

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    const value = cleanCode(code);
    if (!value) return fail(COPY.wrongCode);
    setError(null);
    setPending(true);
    const result = await activateTotp(value);
    setPending(false);
    if (isNetworkFailure(result)) return fail(COPY.network);
    if (needsReauthentication(result)) return onReauth();
    if (isRateLimited(result)) return fail(COPY.tooMany);
    if (result.status === 200) return onActivated();
    fail(COPY.wrongCode);
  };

  const [copyError, setCopyError] = useState<string | null>(null);
  const copyKey = async () => {
    if (!secret) return;
    setCopyError(null);
    try {
      await navigator.clipboard.writeText(secret.secret.replace(/\s+/g, ""));
      toast.success("Key copied");
    } catch {
      const message = "Could not copy. Select the key and copy it.";
      setCopyError(message);
      toast.error(message);
    }
  };

  return (
    <AuthCard ref={headingRef} title="Set up two-step sign-in" eyebrow="Step 1 of 2">
      <p className="leading-normal">
        Story Studio asks for a code from an authenticator app every time you sign in. Scan this QR
        code.
      </p>
      {loadError ? (
        <ErrorState error={loadError} onRetry={() => void load()} />
      ) : !secret ? (
        <SetupSkeleton />
      ) : (
        <>
          <div
            role="img"
            aria-label="QR code for your authenticator app"
            className="size-48 self-center rounded [&>svg]:size-full"
            style={{ backgroundColor: QR_COLORS.light }}
            // uqr builds a plain <svg> of rects/paths from the otpauth:// URL (no user HTML)
            dangerouslySetInnerHTML={{
              __html: renderSVG(secret.url, {
                border: 2,
                blackColor: QR_COLORS.dark,
                whiteColor: QR_COLORS.light,
              }),
            }}
          />
          <div className="flex flex-col gap-2">
            <p className="text-sm leading-normal">Can&apos;t scan? Enter this key instead:</p>
            <code className="font-mono text-sm break-all select-all" data-testid="totp-key">
              {groupKey(secret.secret)}
            </code>
            <Button type="button" variant="outline" className="self-start" onClick={copyKey}>
              Copy key
            </Button>
            <FormAlert message={copyError} />
          </div>
          <form method="post" onSubmit={onSubmit} className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="setup-code">6-digit code from the app</Label>
              <Input
                id="setup-code"
                ref={codeRef}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                required
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={7}
                className="font-mono"
                aria-invalid={error ? true : undefined}
                aria-describedby={error ? "setup-code-error" : undefined}
              />
            </div>
            <FormAlert id="setup-code-error" message={error} />
            <Button type="submit">{pending ? "Confirming…" : "Confirm"}</Button>
          </form>
        </>
      )}
      <SignOutButton />
    </AuthCard>
  );
}

/** Step 2 of 2: the 10 recovery codes, shown once here. */
function RecoveryCodesStep({
  headingRef,
  onReauth,
  onDone,
}: {
  headingRef: HeadingRef;
  onReauth: () => void;
  onDone: () => void;
}) {
  const [codes, setCodes] = useState<string[] | null>(null);
  const [loadError, setLoadError] = useState<unknown>(null);
  const [saved, setSaved] = useState(false);
  const [tickError, setTickError] = useState<string | null>(null);
  const checkboxRef = useRef<HTMLButtonElement>(null);

  const reauthRef = useRef(onReauth);
  useEffect(() => {
    reauthRef.current = onReauth;
  });
  const load = useCallback(async () => {
    setLoadError(null);
    const { codes: list, result } = await getRecoveryCodes();
    if (list) setCodes(list);
    else if (needsReauthentication(result)) reauthRef.current();
    else setLoadError(authFailure(result));
  }, []);

  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void load();
  }, [load]);

  const download = () => {
    if (!codes) return;
    const blob = new Blob([recoveryCodesText(codes)], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = RECOVERY_CODES_FILENAME;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const [copyError, setCopyError] = useState<string | null>(null);
  const copyAll = async () => {
    if (!codes) return;
    setCopyError(null);
    try {
      await navigator.clipboard.writeText(recoveryCodesText(codes));
      toast.success("Recovery codes copied");
    } catch {
      setCopyError("Could not copy. Use Download instead.");
      toast.error("Could not copy. Use Download instead.");
    }
  };

  const onContinue = () => {
    if (!saved) {
      setTickError(COPY.tickBox);
      checkboxRef.current?.focus();
      return;
    }
    onDone();
  };

  return (
    <AuthCard ref={headingRef} title="Save your recovery codes" eyebrow="Step 2 of 2">
      <p className="leading-normal">
        Each code works once if you lose your phone. Keep them somewhere safe. You can see them
        again on your profile after entering a code.
      </p>
      {loadError ? (
        <ErrorState error={loadError} onRetry={() => void load()} />
      ) : !codes ? (
        <SetupSkeleton />
      ) : (
        <>
          <ol
            aria-label="Recovery codes"
            className="grid grid-cols-2 gap-x-4 gap-y-1 rounded border border-subtle bg-panel p-3 font-mono text-sm"
          >
            {codes.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ol>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" onClick={download}>
              Download
            </Button>
            <Button type="button" variant="outline" onClick={copyAll}>
              Copy all
            </Button>
          </div>
          <FormAlert message={copyError} />
          <div className="flex flex-col gap-1">
            {/* the whole row is the label: a 44-px hit area around the 20-px box */}
            <Label
              htmlFor="codes-saved"
              className="flex min-h-11 cursor-pointer items-center gap-3 lg:min-h-9"
            >
              <Checkbox
                id="codes-saved"
                ref={checkboxRef}
                checked={saved}
                onCheckedChange={(v) => {
                  setSaved(v === true);
                  if (v === true) setTickError(null);
                }}
                aria-invalid={tickError ? true : undefined}
                aria-describedby={tickError ? "codes-saved-error" : undefined}
                className="size-5"
              />
              I have saved my recovery codes
            </Label>
            {tickError ? (
              <p id="codes-saved-error" className="text-sm text-conflict-error">
                {tickError}
              </p>
            ) : null}
          </div>
          <Button type="button" onClick={onContinue}>
            Continue
          </Button>
        </>
      )}
      <SignOutButton />
    </AuthCard>
  );
}
