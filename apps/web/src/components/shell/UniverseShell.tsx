"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { AppHeader } from "@/components/shell/AppHeader";
import { ErrorState } from "@/components/ui/ErrorState";
import { Skeleton } from "@/components/ui/skeleton";
import { useUniverseBySlug } from "@/features/universes";
import { ApiError } from "@/lib/errors";
import { StudioShell } from "./StudioShell";
import { accessFor, UniverseProvider } from "./UniverseContext";

/** Resolves `/projects/{slug}` (GET /projects/by-slug/) and renders the shell (contracts/ui.md §6). */
export function UniverseShell({ slug, children }: { slug: string; children: ReactNode }) {
  const query = useUniverseBySlug(slug);

  if (query.data)
    return (
      <UniverseProvider value={accessFor(query.data)}>
        <StudioShell>{children}</StudioShell>
      </UniverseProvider>
    );

  if (query.isError && query.error instanceof ApiError && query.error.status === 404)
    return <UniverseNotFound />;

  if (query.isError)
    return (
      <>
        <AppHeader />
        <main id="main" tabIndex={-1} className="mx-auto max-w-2xl p-6">
          <h1 className="sr-only">Universe</h1>
          <ErrorState error={query.error} onRetry={() => void query.refetch()} />
        </main>
      </>
    );

  return (
    <div aria-busy="true">
      <div className="flex h-14 items-center border-b border-subtle bg-paper px-4">
        <Skeleton className="h-6 w-40" />
      </div>
      <main id="main" tabIndex={-1} className="flex max-w-3xl flex-col gap-4 p-6 lg:pl-68">
        <span className="sr-only">Loading universe</span>
        <Skeleton className="h-9 w-64" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-5/6" />
        <Skeleton className="h-4 w-2/3" />
      </main>
    </div>
  );
}

/** 404 for a missing, trashed or not-shared universe: the same page in every case. */
export function UniverseNotFound() {
  return (
    <>
      <AppHeader />
      <main id="main" tabIndex={-1} className="mx-auto flex max-w-2xl flex-col gap-4 px-4 py-10">
        <h1 className="font-serif text-3xl leading-normal">Universe not found</h1>
        <p className="leading-[1.75]">
          This universe doesn&apos;t exist or you don&apos;t have access.
        </p>
        <Link
          href="/"
          className="inline-flex min-h-11 items-center self-start text-accent underline-offset-4 hover:underline lg:min-h-9"
        >
          Back to universes
        </Link>
      </main>
    </>
  );
}
