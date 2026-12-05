"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useId, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { universeKeys, type Project } from "../api";
import { ARCHIVED_MESSAGE, ProjectGeneralForm, ProjectGeneralReadOnly } from "./ProjectGeneralForm";
import { MoveToTrashDialog, trashDays, useUniverseLifecycle } from "./UniverseActions";

/** Settings → General (contracts/ui.md §7): the form or read-only values, then the Danger zone. */
export function GeneralSettings({
  project,
  canEdit,
  isOwner,
}: {
  project: Project;
  canEdit: boolean;
  isOwner: boolean;
}) {
  const queryClient = useQueryClient();
  const [archivedAlert, setArchivedAlert] = useState(false);

  const onArchived = () => {
    setArchivedAlert(true);
    void queryClient.invalidateQueries({ queryKey: universeKeys.bySlug(project.slug) });
  };

  return (
    <>
      <section aria-labelledby="general-heading" className="flex flex-col gap-4">
        <h2 id="general-heading" className="font-serif text-2xl leading-normal">
          General
        </h2>
        <div role="alert" className={archivedAlert ? "text-sm text-conflict-error" : undefined}>
          {archivedAlert && !canEdit ? ARCHIVED_MESSAGE : null}
        </div>
        {canEdit ? (
          <ProjectGeneralForm key={project.id} project={project} onArchived={onArchived} />
        ) : (
          <ProjectGeneralReadOnly project={project} />
        )}
      </section>
      {isOwner ? <DangerZone project={project} /> : null}
    </>
  );
}

function DangerZone({ project }: { project: Project }) {
  const router = useRouter();
  const headingId = useId();
  const [error, setError] = useState<string | null>(null);
  const lifecycle = useUniverseLifecycle(setError);
  const [trashOpen, setTrashOpen] = useState(false);
  const trashRef = useRef<HTMLButtonElement>(null);
  const archived = project.archived_at !== null;

  const toggle = async () => {
    setError(null);
    setError(archived ? await lifecycle.unarchive(project) : await lifecycle.archive(project));
  };

  const row = "flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between";
  const button = "w-full sm:w-auto";
  return (
    <section
      aria-labelledby={headingId}
      className="flex flex-col gap-4 rounded-md border border-conflict-error p-4"
    >
      <h3 id={headingId} className="text-lg font-semibold">
        Danger zone
      </h3>
      <div className={row}>
        <div>
          <p className="font-medium">{archived ? "Unarchive universe" : "Archive universe"}</p>
          <p className="text-sm text-muted">
            {archived
              ? "Show it in the list again and allow changes."
              : "Hide it from the list; read-only."}
          </p>
        </div>
        <Button
          variant="outline"
          className={button}
          disabled={lifecycle.pending}
          onClick={() => void toggle()}
        >
          {archived ? "Unarchive universe" : "Archive universe"}
        </Button>
      </div>
      {archived ? null : (
        <div className={row}>
          <div>
            <p className="font-medium">Move to Trash</p>
            <p className="text-sm text-muted">Restore within {trashDays(project)} days.</p>
          </div>
          <Button
            ref={trashRef}
            variant="destructive"
            className={button}
            onClick={() => setTrashOpen(true)}
          >
            Move to Trash
          </Button>
          <MoveToTrashDialog
            project={project}
            open={trashOpen}
            onOpenChange={setTrashOpen}
            returnFocusRef={trashRef}
            onTrashed={() => router.replace("/")}
          />
        </div>
      )}
      <div role="alert" className={error ? "text-sm text-conflict-error" : undefined}>
        {error}
      </div>
    </section>
  );
}
