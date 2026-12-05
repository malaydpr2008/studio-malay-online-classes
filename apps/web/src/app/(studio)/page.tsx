import type { Metadata } from "next";
import { Suspense } from "react";
import { AppHeader } from "@/components/shell/AppHeader";
import { OfflineBanner } from "@/components/ui/OfflineBanner";
import { DashboardView } from "@/features/universes";

export const metadata: Metadata = { title: "Universes · Story Studio" };

/** `/` Universes dashboard (contracts/ui.md §4). */
export default function DashboardPage() {
  return (
    <>
      <AppHeader />
      <main id="main" tabIndex={-1} className="mx-auto flex w-full max-w-6xl flex-col px-4 py-6">
        <OfflineBanner />
        <Suspense>
          <DashboardView />
        </Suspense>
      </main>
    </>
  );
}
