"use client";

import { createContext, useContext } from "react";
import type { Project } from "@/features/universes";

export type UniverseAccess = {
  project: Project;
  /** archived universes are read-only for everyone (Clarification Q3) */
  archived: boolean;
  /** the role table decides; the UI only reads `my_role` (contracts/ui.md §0) */
  canEdit: boolean;
  /** archive, trash, restore and delete forever are the owner's (contracts/api.md §2) */
  isOwner: boolean;
};

const UniverseContext = createContext<UniverseAccess | null>(null);

export const UniverseProvider = UniverseContext.Provider;

/** The open universe (inside /projects/[slug]). */
export function useUniverse(): UniverseAccess {
  const value = useContext(UniverseContext);
  if (!value) throw new Error("useUniverse() outside the universe shell");
  return value;
}

export function accessFor(project: Project): UniverseAccess {
  const archived = project.archived_at !== null;
  const isOwner = project.my_role === "owner";
  // `projects.project` update is the owner's only (contracts/api.md §2: editor `r`)
  const canEdit = !archived && isOwner;
  return { project, archived, canEdit, isOwner };
}
