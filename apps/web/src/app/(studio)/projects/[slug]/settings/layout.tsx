import type { ReactNode } from "react";
import { SettingsLayoutClient } from "@/features/universes/components/SettingsPages";

/** `/projects/[slug]/settings/…` (contracts/ui.md §7). */
export default function SettingsLayout({ children }: { children: ReactNode }) {
  return <SettingsLayoutClient>{children}</SettingsLayoutClient>;
}
