"use client";

import { useState, type RefObject } from "react";
import { toast } from "sonner";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/components/ui/ErrorState";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError } from "@/lib/errors";
import {
  usePurgeUniverse,
  useTrashUniverse,
  useUniverseAction,
  type ProjectListItem,
} from "../api";

type Target = Pick<ProjectListItem, "id" | "slug" | "title"> & {
  settings?: { trash_days?: number };
};

const UNDO_MS = 8000;

/**
 * Closing a dialog that has no Radix trigger: focus goes back to the opener if it is still on the
 * page (a removed card's neighbour is focused by the dashboard instead; contracts/ui.md §4).
 */
function returnFocus(event: Event, ref?: RefObject<HTMLElement | null>): void {
  event.preventDefault();
  const el = ref?.current;
  if (el?.isConnected) el.focus();
}

/** Trash keeps universes this many days (`settings.trash_days`; 30 when absent). */
export function trashDays(project: { settings?: { trash_days?: number } }): number {
  return project.settings?.trash_days ?? 30;
}

/** An Undo that failed: a toast plus the caller's inline place (toasts are never the only place). */
function undoFailed(error: unknown, onUndoError?: (message: string) => void): void {
  const message = `Undo failed. ${errorMessage(error)}`;
  toast.error(message);
  onUndoError?.(message);
}

/**
 * Archive / Unarchive / Restore with the toasts of contracts/ui.md §4 (Undo on archive and
 * unarchive). Errors are returned for the caller to show inline (toasts are never the only place).
 */
export function useUniverseLifecycle(onUndoError?: (message: string) => void) {
  const archive = useUniverseAction("archive");
  const unarchive = useUniverseAction("unarchive");
  const restore = useUniverseAction("restore");

  const run = async (
    mutation: typeof archive,
    id: string,
    message: string,
    undo?: () => Promise<unknown>,
  ): Promise<string | null> => {
    try {
      await mutation.mutateAsync(id);
      toast.success(
        message,
        undo
          ? {
              duration: UNDO_MS,
              action: { label: "Undo", onClick: () => void undo() },
            }
          : undefined,
      );
      return null;
    } catch (error) {
      return errorMessage(error);
    }
  };

  return {
    archive: (p: Target) =>
      run(archive, p.id, "Archived", () =>
        unarchive.mutateAsync(p.id).catch((e: unknown) => undoFailed(e, onUndoError)),
      ),
    unarchive: (p: Target) =>
      run(unarchive, p.id, "Unarchived", () =>
        archive.mutateAsync(p.id).catch((e: unknown) => undoFailed(e, onUndoError)),
      ),
    restore: (p: Target) => run(restore, p.id, "Restored"),
    pending: archive.isPending || unarchive.isPending || restore.isPending,
  };
}

/** "Move {title} to Trash?" (contracts/ui.md §4). */
export function MoveToTrashDialog({
  project,
  open,
  onOpenChange,
  onTrashed,
  onUndoError,
  returnFocusRef,
}: {
  project: Target;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onTrashed: () => void;
  /** where a failed "Undo" (restore) is shown besides the toast */
  onUndoError?: (message: string) => void;
  /** the button that opened the dialog (there is no Radix trigger: menus and cards open it) */
  returnFocusRef?: RefObject<HTMLElement | null>;
}) {
  const trash = useTrashUniverse();
  const restore = useUniverseAction("restore");
  const [error, setError] = useState<string | null>(null);
  const days = trashDays(project);

  const confirm = async () => {
    setError(null);
    try {
      await trash.mutateAsync(project);
      onOpenChange(false);
      onTrashed();
      toast.success("Moved to Trash", {
        duration: UNDO_MS,
        action: {
          label: "Undo",
          onClick: () =>
            void restore.mutateAsync(project.id).catch((e: unknown) => undoFailed(e, onUndoError)),
        },
      });
    } catch (e) {
      setError(errorMessage(e));
    }
  };

  return (
    <AlertDialog
      open={open}
      onOpenChange={(next) => {
        if (next) setError(null);
        onOpenChange(next);
      }}
    >
      <AlertDialogContent onCloseAutoFocus={(e) => returnFocus(e, returnFocusRef)}>
        <AlertDialogHeader>
          <AlertDialogTitle>Move {project.title} to Trash?</AlertDialogTitle>
          <AlertDialogDescription>
            You can restore it from Trash for {days} days. After that it is deleted forever.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <div role="alert" className={error ? "text-sm text-conflict-error" : undefined}>
          {error}
        </div>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          {/* a plain button: the dialog stays open until the server answers */}
          <Button variant="destructive" onClick={() => void confirm()}>
            {trash.isPending ? "Moving…" : "Move to Trash"}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

/** "Delete {title} forever?" with the typed title (exact, no trimming; the server compares NFC). */
export function DeleteForeverDialog({
  project,
  open,
  onOpenChange,
  onDeleted,
  returnFocusRef,
}: {
  project: Target;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onDeleted: () => void;
  returnFocusRef?: RefObject<HTMLElement | null>;
}) {
  const purge = usePurgeUniverse();
  const [typed, setTyped] = useState("");
  const [fieldErr, setFieldErr] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const matches = typed === project.title;

  const confirm = async () => {
    if (!matches) return;
    setFieldErr(null);
    setError(null);
    try {
      await purge.mutateAsync({ id: project.id, confirmTitle: typed });
      onOpenChange(false);
      onDeleted();
      toast.success("Deleted forever");
    } catch (e) {
      if (e instanceof ApiError && e.code === "purge_confirmation_mismatch")
        setFieldErr("The title doesn't match.");
      else setError(errorMessage(e));
    }
  };

  return (
    <AlertDialog
      open={open}
      onOpenChange={(next) => {
        if (next) {
          setTyped("");
          setFieldErr(null);
          setError(null);
        }
        onOpenChange(next);
      }}
    >
      <AlertDialogContent onCloseAutoFocus={(e) => returnFocus(e, returnFocusRef)}>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete {project.title} forever?</AlertDialogTitle>
          <AlertDialogDescription>
            This removes the universe and everything in it. It can&apos;t be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <form
          method="post"
          className="flex flex-col gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            void confirm();
          }}
        >
          <Label htmlFor={`purge-${project.id}`}>Type {project.title} to confirm</Label>
          <Input
            id={`purge-${project.id}`}
            value={typed}
            autoComplete="off"
            spellCheck={false}
            onChange={(e) => setTyped(e.target.value)}
            aria-invalid={fieldErr ? true : undefined}
            aria-describedby={fieldErr ? `purge-${project.id}-error` : undefined}
          />
          {fieldErr ? (
            <p id={`purge-${project.id}-error`} className="text-sm text-conflict-error">
              {fieldErr}
            </p>
          ) : null}
          <div role="alert" className={error ? "text-sm text-conflict-error" : undefined}>
            {error}
          </div>
          <AlertDialogFooter className="mt-2">
            <AlertDialogCancel type="button">Cancel</AlertDialogCancel>
            <Button type="submit" variant="destructive" disabled={!matches}>
              {purge.isPending ? "Deleting…" : "Delete forever"}
            </Button>
          </AlertDialogFooter>
        </form>
      </AlertDialogContent>
    </AlertDialog>
  );
}
