"use client";

import type { Me } from "@studio/api-client";
import { useRouter } from "next/navigation";
import { createContext, useContext, useEffect, type ReactNode } from "react";
import { ErrorState } from "@/components/ui/ErrorState";
import { Skeleton } from "@/components/ui/skeleton";
import { applyTheme } from "@/components/ui/ThemeSwitcher";
import { useMeQuery } from "@/features/me";
import { isMfaSetupRequired, isNotAuthenticated } from "@/lib/errors";
import { currentPath, mfaSetupPath } from "@/lib/redirects";
import { THEMES, type Theme } from "@/styles/tokens";

const SessionContext = createContext<Me | null>(null);

/** The signed-in user (inside the studio only). `me.timezone` drives date formatting. */
export function useSession(): Me {
  const me = useContext(SessionContext);
  if (!me) throw new Error("useSession() outside <SessionGate>");
  return me;
}

/**
 * contracts/ui.md §0 Session gate: loads GET /api/v1/me/ (full-page skeleton meanwhile), sends an
 * account without two-step sign-in to the setup, applies the saved theme, provides `me`.
 */
export function SessionGate({ children }: { children: ReactNode }) {
  const router = useRouter();
  const query = useMeQuery();
  const me = query.data;

  useEffect(() => {
    if (!me) return;
    if (!me.mfa_enabled) {
      router.replace(mfaSetupPath(currentPath(window.location)));
      return;
    }
    const theme = me.preferred_theme as Theme;
    if (THEMES.includes(theme) && document.documentElement.getAttribute("data-theme") !== theme)
      applyTheme(theme);
  }, [me, router]);

  if (me && me.mfa_enabled)
    return <SessionContext.Provider value={me}>{children}</SessionContext.Provider>;

  // 401 / 403 are redirected by the global handler (lib/query.ts); keep the skeleton meanwhile
  const redirecting =
    query.isError && (isNotAuthenticated(query.error) || isMfaSetupRequired(query.error));
  if (query.isError && !redirecting)
    return (
      <main id="main" tabIndex={-1} className="mx-auto max-w-2xl p-6">
        <h1 className="sr-only">Story Studio</h1>
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      </main>
    );
  return <FullPageSkeleton />;
}

function FullPageSkeleton() {
  return (
    <div aria-busy="true">
      <div className="flex h-14 items-center justify-between border-b border-subtle bg-paper px-4">
        <Skeleton className="h-5 w-32" />
        <Skeleton className="h-8 w-24" />
      </div>
      <main id="main" tabIndex={-1} className="mx-auto flex max-w-6xl flex-col gap-4 p-6">
        <span className="sr-only">Loading</span>
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-4 w-full max-w-md" />
        <Skeleton className="h-4 w-full max-w-sm" />
      </main>
    </div>
  );
}
