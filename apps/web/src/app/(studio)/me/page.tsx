import type { Metadata } from "next";
import { AppHeader } from "@/components/shell/AppHeader";
import { OfflineBanner } from "@/components/ui/OfflineBanner";
import { MePage } from "@/features/me/components/MePage";

export const metadata: Metadata = { title: "Your profile · Story Studio" };

/** `/me` profile and preferences (contracts/ui.md §5). */
export default function ProfilePage() {
  return (
    <>
      <AppHeader />
      <main id="main" tabIndex={-1} className="mx-auto flex w-full max-w-2xl flex-col px-4 py-6">
        <OfflineBanner />
        <MePage />
      </main>
    </>
  );
}
