import type { ReactNode } from "react";
import { UniverseShell } from "@/components/shell/UniverseShell";

/** `/projects/[slug]/…`: resolves the slug and renders the three-pane shell (contracts/ui.md §6). */
export default async function UniverseLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  return <UniverseShell slug={decodeURIComponent(slug)}>{children}</UniverseShell>;
}
