"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { cleanCode, RECOVERY_CODES_FILENAME, recoveryCodesText } from "@/features/auth/lib/format";
import { COPY } from "@/features/auth/lib/copy";
import {
  getRecoveryCodes,
  isNetworkFailure,
  isRateLimited,
  reauthenticate,
  reauthenticate2fa,
  reauthKind,
  regenerateRecoveryCodes,
  type AuthResult,
} from "@/lib/auth";
import { meKeys, useRecoveryCodeCount } from "../api";
import { recoveryCountText } from "../lib/prefs";
import { InlineAlert, Section } from "./Section";

type Mode = "show" | "regenerate";
type Step =
  | { kind: "confirm" }
  | { kind: "loading" }
  | { kind: "code" }
  | { kind: "password" }
  | { kind: "codes"; codes: string[] };

/** Security (contracts/ui.md §5): two-step is on; recovery codes can be shown or made anew. */
export function SecuritySection() {
  const count = useRecoveryCodeCount();
  const [open, setOpen] = useState<Mode | null>(null);
  const summary = count.data ? recoveryCountText(count.data.unused, count.data.total) : null;

  return (
    <Section title="Security">
      <p>Two-step sign-in is on. It can&apos;t be turned off.</p>
      {count.isPending ? (
        <Skeleton className="h-5 w-56" />
      ) : summary ? (
        <div className="flex flex-col gap-1">
          <p>{summary.text}</p>
          {summary.warn ? (
            <p className="text-conflict-warning">Make new recovery codes soon.</p>
          ) : null}
        </div>
      ) : (
        <p className="text-muted">Could not load the recovery codes.</p>
      )}
      {/* each dialog has its trigger, so closing returns focus to it (Radix) */}
      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
        <Dialog open={open === "show"} onOpenChange={(next) => setOpen(next ? "show" : null)}>
          <DialogTrigger asChild>
            <Button variant="outline" className="w-full sm:w-auto">
              Show recovery codes
            </Button>
          </DialogTrigger>
          <DialogContent className="max-h-dvh overflow-y-auto">
            <DialogTitle>Recovery codes</DialogTitle>
            <DialogDescription className="sr-only">
              Your unused recovery codes. Each code works once.
            </DialogDescription>
            {open === "show" ? <CodesFlow mode="show" onClose={() => setOpen(null)} /> : null}
          </DialogContent>
        </Dialog>
        <AlertDialog
          open={open === "regenerate"}
          onOpenChange={(next) => setOpen(next ? "regenerate" : null)}
        >
          <AlertDialogTrigger asChild>
            <Button variant="outline" className="w-full sm:w-auto">
              Make new recovery codes
            </Button>
          </AlertDialogTrigger>
          <AlertDialogContent className="max-h-dvh overflow-y-auto">
            <AlertDialogHeader>
              <AlertDialogTitle>Make new recovery codes?</AlertDialogTitle>
              <AlertDialogDescription>Your old codes stop working.</AlertDialogDescription>
            </AlertDialogHeader>
            {open === "regenerate" ? (
              <CodesFlow mode="regenerate" onClose={() => setOpen(null)} />
            ) : null}
          </AlertDialogContent>
        </AlertDialog>
      </div>
      <p className="text-sm text-muted">Lost your phone? Sign in with a recovery code.</p>
    </Section>
  );
}

/** confirm (regenerate only) → re-authenticate if asked (code, else password) → the list. */
function CodesFlow({ mode, onClose }: { mode: Mode; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [step, setStep] = useState<Step>(
    mode === "show" ? { kind: "loading" } : { kind: "confirm" },
  );
  const [error, setError] = useState<string | null>(null);
  const [value, setValue] = useState("");
  const [pending, setPending] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const started = useRef(false);

  const fail = (message: string) => {
    setError(message);
    inputRef.current?.focus();
    inputRef.current?.select();
  };

  /** Fetch (show) or make (regenerate) the codes; a 401 asks for re-authentication first. */
  const run = async () => {
    setError(null);
    let result: AuthResult;
    let codes: string[] | null = null;
    if (mode === "show") {
      const got = await getRecoveryCodes();
      result = got.result;
      codes = got.codes;
    } else {
      result = await regenerateRecoveryCodes();
      if (result.status === 200) {
        const got = await getRecoveryCodes();
        result = got.result;
        codes = got.codes;
        void queryClient.invalidateQueries({ queryKey: meKeys.recoveryCount() });
      }
    }
    if (codes) {
      setStep({ kind: "codes", codes });
      if (mode === "regenerate") toast.success("New recovery codes made");
      return;
    }
    const kind = reauthKind(result);
    if (kind) {
      setValue("");
      setStep({ kind });
      return;
    }
    setStep(mode === "show" ? { kind: "code" } : { kind: "confirm" });
    setError(isNetworkFailure(result) ? COPY.network : COPY.somethingWrong);
  };

  const runRef = useRef(run);
  useEffect(() => {
    runRef.current = run;
  });
  useEffect(() => {
    if (mode !== "show" || started.current) return;
    started.current = true;
    void runRef.current();
  }, [mode]);

  const confirmReauth = async (e: React.FormEvent) => {
    e.preventDefault();
    const input = step.kind === "code" ? cleanCode(value) : value;
    if (!input) return fail(step.kind === "code" ? COPY.wrongCode : COPY.wrongPassword);
    setPending(true);
    const result =
      step.kind === "code" ? await reauthenticate2fa(input) : await reauthenticate(input);
    if (isNetworkFailure(result)) {
      setPending(false);
      return fail(COPY.network);
    }
    if (isRateLimited(result)) {
      setPending(false);
      return fail(COPY.tooMany);
    }
    if (result.status !== 200) {
      setPending(false);
      return fail(step.kind === "code" ? COPY.wrongCode : COPY.wrongPassword);
    }
    await run();
    setPending(false);
  };

  if (step.kind === "confirm")
    return (
      <>
        <InlineAlert message={error} />
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <Button
            onClick={() => {
              setPending(true);
              void run().finally(() => setPending(false));
            }}
          >
            {pending ? "Making…" : "Make new codes"}
          </Button>
        </AlertDialogFooter>
      </>
    );

  if (step.kind === "loading")
    return (
      <div aria-busy="true" className="flex flex-col gap-2">
        <span className="sr-only">Loading recovery codes</span>
        <Skeleton className="h-5 w-full" />
        <Skeleton className="h-5 w-2/3" />
      </div>
    );

  if (step.kind === "code" || step.kind === "password") {
    const isCode = step.kind === "code";
    const id = isCode ? "reauth-code" : "reauth-password";
    return (
      <form
        method="post"
        noValidate
        onSubmit={(e) => void confirmReauth(e)}
        className="flex flex-col gap-4"
      >
        <p className="leading-normal">
          {isCode
            ? "Enter the 6-digit code from your authenticator app to continue."
            : "Enter your password to continue."}
        </p>
        <div className="flex flex-col gap-2">
          <Label htmlFor={id}>{isCode ? "Code from your authenticator app" : "Password"}</Label>
          <Input
            key={id}
            id={id}
            ref={inputRef}
            type={isCode ? "text" : "password"}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            autoComplete={isCode ? "one-time-code" : "current-password"}
            inputMode={isCode ? "numeric" : undefined}
            maxLength={isCode ? 7 : undefined}
            spellCheck={false}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? `${id}-error` : undefined}
            // eslint-disable-next-line jsx-a11y/no-autofocus -- the only field of the step
            autoFocus
          />
          {error ? (
            <p id={`${id}-error`} role="alert" className="text-sm text-conflict-error">
              {error}
            </p>
          ) : null}
        </div>
        <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit">{pending ? "Checking…" : "Continue"}</Button>
        </div>
      </form>
    );
  }

  return <CodesList codes={step.codes} onDone={onClose} />;
}

function CodesList({ codes, onDone }: { codes: string[]; onDone: () => void }) {
  const [copyError, setCopyError] = useState<string | null>(null);
  const download = () => {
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
  const copyAll = async () => {
    setCopyError(null);
    try {
      await navigator.clipboard.writeText(recoveryCodesText(codes));
      toast.success("Recovery codes copied");
    } catch {
      setCopyError("Could not copy. Use Download instead.");
      toast.error("Could not copy. Use Download instead.");
    }
  };
  return (
    <div className="flex flex-col gap-4">
      <p className="leading-normal">Each code works once. Keep them somewhere safe.</p>
      <ol
        aria-label="Recovery codes"
        className="grid grid-cols-2 gap-x-4 gap-y-1 rounded border border-subtle bg-panel p-3 font-mono text-sm"
      >
        {codes.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ol>
      <InlineAlert message={copyError} />
      <DialogFooter className="flex-col gap-2 sm:flex-row">
        <Button type="button" variant="outline" onClick={download}>
          Download
        </Button>
        <Button type="button" variant="outline" onClick={() => void copyAll()}>
          Copy all
        </Button>
        <Button type="button" onClick={onDone}>
          Done
        </Button>
      </DialogFooter>
    </div>
  );
}
