"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { ErrorState } from "@/components/ui/ErrorState";
import { Skeleton } from "@/components/ui/skeleton";
import { applyTheme } from "@/components/ui/ThemeSwitcher";
import { api } from "@/lib/api";
import { authFailure, getSession, isNetworkFailure } from "@/lib/auth";
import { loginPath, safeNext } from "@/lib/redirects";
import { THEMES, type Theme } from "@/styles/tokens";
import { AuthCard } from "./AuthCard";
import { CodeStep } from "./CodeStep";
import { SetupFlow } from "./SetupFlow";

type Mode = "loading" | "failed" | "code" | "setup";

/** Applies the user's saved theme (contracts/ui.md §2a Success); quiet on failure. */
async function applySavedTheme(): Promise<boolean | null> {
  try {
    const { data } = await api().GET("/api/v1/me/");
    if (!data) return null;
    if ((THEMES as readonly string[]).includes(data.preferred_theme))
      applyTheme(data.preferred_theme as Theme);
    return data.mfa_enabled;
  } catch {
    return null;
  }
}

/**
 * /auth/mfa (contracts/ui.md §2): the code step after the password, or the required first-time
 * setup (`?setup=1`, or whenever the signed-in account has no authenticator).
 */
export function MfaFlow() {
  const router = useRouter();
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const [mode, setMode] = useState<Mode>("loading");
  const [failure, setFailure] = useState<unknown>(null);

  const decide = useCallback(async () => {
    setMode("loading");
    const session = await getSession();
    if (isNetworkFailure(session)) {
      setFailure(authFailure(session));
      return setMode("failed");
    }
    if (session.pendingFlow === "mfa_authenticate") return setMode("code");
    if (session.status !== 200 || !session.isAuthenticated) {
      router.replace(loginPath(params.get("next")));
      return;
    }
    const mfaEnabled = await applySavedTheme();
    if (mfaEnabled === false) return setMode("setup");
    if (mfaEnabled === true) {
      router.replace(next);
      return;
    }
    // the profile could not be read (GET /me/ failed)
    setFailure(new Error("Could not load your account. Try again."));
    setMode("failed");
  }, [router, params, next]);

  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void decide();
  }, [decide]);

  const finish = async () => {
    await applySavedTheme();
    router.replace(next);
  };

  if (mode === "code")
    return (
      <CodeStep
        onSignedIn={() => void finish()}
        onSessionLost={() => router.replace(loginPath(params.get("next")))}
      />
    );
  if (mode === "setup") return <SetupFlow onDone={() => router.replace(next)} />;
  return (
    <AuthCard title="Two-step sign-in">
      {mode === "failed" ? (
        <ErrorState error={failure} onRetry={() => void decide()} />
      ) : (
        <div aria-busy="true" className="flex flex-col gap-3">
          <span className="sr-only">Loading</span>
          <Skeleton className="h-4 w-3/4" />
          <Skeleton className="h-11 w-full" />
        </div>
      )}
    </AuthCard>
  );
}
