import { AppHeader } from "@/components/shell/AppHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { OfflineBanner } from "@/components/ui/OfflineBanner";

// Placeholder until Slice 001 US2 builds the Universes dashboard (contracts/ui.md §4).
export default function DashboardPage() {
  return (
    <>
      <AppHeader />
      <main id="main" tabIndex={-1} className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-6">
        <OfflineBanner />
        <h1 className="font-serif text-3xl leading-normal">Universes</h1>
        <EmptyState message="No universes yet. Start your first one." />
      </main>
    </>
  );
}
