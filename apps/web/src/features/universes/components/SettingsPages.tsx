"use client";

import type { ReactNode } from "react";
import { useUniverse } from "@/components/shell/UniverseContext";
import { GeneralSettings } from "./GeneralSettings";
import { SettingsFrame } from "./SettingsNav";
import { TrashSettings } from "./TrashSettings";

/** Client entry points for the settings routes (they read the open universe from context). */
export function SettingsLayoutClient({ children }: { children: ReactNode }) {
  const { project } = useUniverse();
  return <SettingsFrame slug={project.slug}>{children}</SettingsFrame>;
}

export function GeneralSettingsPage() {
  const { project, canEdit, isOwner } = useUniverse();
  return <GeneralSettings project={project} canEdit={canEdit} isOwner={isOwner} />;
}

export function TrashSettingsPage() {
  const { project } = useUniverse();
  return <TrashSettings project={project} />;
}
