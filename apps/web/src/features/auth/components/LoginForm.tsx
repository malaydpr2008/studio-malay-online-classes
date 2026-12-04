"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { applyTheme } from "@/components/ui/ThemeSwitcher";
import { api, readCookie } from "@/lib/api";
import {
  getConfig,
  isNetworkFailure,
  isRateLimited,
  PROVIDER_REDIRECT_URL,
  signIn,
} from "@/lib/auth";
import { mfaPath, mfaSetupPath, safeNext } from "@/lib/redirects";
import { THEMES, type Theme } from "@/styles/tokens";
import { COPY } from "../lib/copy";
import { AuthCard, FormAlert, FormStatus } from "./AuthCard";
import { PasswordInput } from "./PasswordInput";

type Values = { email: string; password: string };

/** After a full sign-in: apply the saved theme, then setup (no authenticator yet) or `next`. */
export async function finishSignIn(next: string, replace: (url: string) => void): Promise<void> {
  try {
    const { data } = await api().GET("/api/v1/me/");
    if (data) {
      if ((THEMES as readonly string[]).includes(data.preferred_theme))
        applyTheme(data.preferred_theme as Theme);
      if (!data.mfa_enabled) {
        replace(mfaSetupPath(next));
        return;
      }
    }
  } catch {
    // the studio's session gate checks again
  }
  replace(next);
}

/** /auth/login (contracts/ui.md §1). No sign-up anywhere. */
export function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const rawNext = params.get("next");
  const next = safeNext(rawNext);
  const [error, setError] = useState<string | null>(
    params.get("error") === "social" ? COPY.socialNotLinked : null,
  );
  const [google, setGoogle] = useState(false);
  const [csrf, setCsrf] = useState("");
  const passwordRef = useRef<HTMLInputElement | null>(null);
  const {
    register,
    handleSubmit,
    formState: { isSubmitting },
  } = useForm<Values>({ defaultValues: { email: "", password: "" } });

  // The config sets the CSRF cookie and tells whether Google is enabled (not awaited by the form).
  useEffect(() => {
    let alive = true;
    void getConfig().then((config) => {
      if (!alive) return;
      setGoogle(config?.providers.some((p) => p.id === "google") ?? false);
      setCsrf(readCookie("csrftoken") ?? "");
    });
    return () => {
      alive = false;
    };
  }, []);

  const failPassword = (message: string) => {
    setError(message);
    passwordRef.current?.focus();
    passwordRef.current?.select();
  };

  const submit = async ({ email, password }: Values) => {
    setError(null);
    const result = await signIn(email.trim(), password);
    if (isNetworkFailure(result)) return failPassword(COPY.network);
    if (isRateLimited(result)) return failPassword(COPY.tooMany);
    if (result.pendingFlow === "mfa_authenticate") {
      router.replace(mfaPath(next));
      return;
    }
    // 409: this browser is already signed in (e.g. in another tab): carry on as signed in
    if ((result.status === 200 && result.isAuthenticated) || result.status === 409) {
      await finishSignIn(next, router.replace);
      return;
    }
    failPassword(COPY.badCredentials);
  };

  const { ref: passwordFieldRef, ...passwordField } = register("password", { required: true });
  const callback = mfaPath(next);

  return (
    <AuthCard title="Sign in to Story Studio">
      {rawNext ? <FormStatus message={COPY.sessionEnded} /> : null}
      {params.get("reset") === "1" ? <FormStatus message={COPY.passwordChanged} /> : null}
      <form
        method="post"
        onSubmit={(e) => void handleSubmit(submit)(e)}
        className="flex flex-col gap-4"
      >
        <div className="flex flex-col gap-2">
          <Label htmlFor="login-email">Email</Label>
          <Input
            id="login-email"
            type="email"
            autoComplete="username"
            required
            // eslint-disable-next-line jsx-a11y/no-autofocus -- contracts/ui.md §1 Focus: Email on load
            autoFocus
            {...register("email", { required: true })}
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="login-password">Password</Label>
          <PasswordInput
            id="login-password"
            autoComplete="current-password"
            required
            {...passwordField}
            ref={(el) => {
              passwordFieldRef(el);
              passwordRef.current = el;
            }}
          />
        </div>
        <FormAlert message={error} />
        <Button type="submit">{isSubmitting ? "Signing in…" : "Sign in"}</Button>
      </form>
      {google ? (
        <>
          <div className="flex items-center gap-3 text-sm text-muted">
            <Separator className="flex-1" />
            <span>or</span>
            <Separator className="flex-1" />
          </div>
          <form method="post" action={PROVIDER_REDIRECT_URL}>
            <input type="hidden" name="provider" value="google" />
            <input type="hidden" name="process" value="login" />
            <input type="hidden" name="callback_url" value={callback} />
            <input type="hidden" name="csrfmiddlewaretoken" value={csrf} />
            <Button type="submit" variant="outline" className="w-full">
              Continue with Google
            </Button>
          </form>
        </>
      ) : null}
      <Link
        href="/auth/reset"
        className="inline-flex min-h-11 items-center text-sm text-accent underline-offset-4 hover:underline lg:min-h-9"
      >
        Forgot password?
      </Link>
    </AuthCard>
  );
}
