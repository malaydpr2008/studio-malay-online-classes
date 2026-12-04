import type { ReactNode } from "react";
import { OfflineBanner } from "@/components/ui/OfflineBanner";
import { ThemeSwitcher } from "@/components/ui/ThemeSwitcher";

/** Sign-in screens (contracts/ui.md §1–§3): centred card, no app navigation. */
export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main id="main" tabIndex={-1} className="flex min-h-screen flex-col">
      <OfflineBanner />
      <div className="flex flex-1 flex-col items-center gap-6 px-4 py-10">
        <p className="font-serif text-xl leading-normal">Story Studio</p>
        {children}
        <ThemeSwitcher />
      </div>
    </main>
  );
}
