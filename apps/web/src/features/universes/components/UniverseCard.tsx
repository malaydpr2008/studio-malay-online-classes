"use client";

import { MoreHorizontal } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId, useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useSession } from "@/components/shell/SessionGate";
import type { ProjectListItem } from "../api";
import { DeleteForeverDialog, MoveToTrashDialog, useUniverseLifecycle } from "./UniverseActions";
import { absoluteDate, absoluteDateTime, editedLabel, visibleGenres } from "../lib/format";

/** Active/Archived card (contracts/ui.md §4 UniverseCard): the title is a stretched link. */
/** Called by a card before it leaves the list: returns "focus the right neighbour" (§4 Focus). */
export type PrepareRemoval = (projectId: string) => () => void;

export function UniverseCard({
  project,
  archivedView,
  prepareRemoval,
  onError,
}: {
  project: ProjectListItem;
  archivedView: boolean;
  prepareRemoval: PrepareRemoval;
  onError: (message: string | null) => void;
}) {
  const me = useSession();
  const router = useRouter();
  const lifecycle = useUniverseLifecycle(onError);
  const [trashOpen, setTrashOpen] = useState(false);
  const actionsRef = useRef<HTMLButtonElement>(null);
  const archived = archivedView || project.archived_at !== null;

  const toggleArchive = async () => {
    const focusNext = prepareRemoval(project.id);
    const error = archived ? await lifecycle.unarchive(project) : await lifecycle.archive(project);
    onError(error);
    if (!error) focusNext();
  };
  const titleId = useId();
  const { shown, more } = visibleGenres(project.genres);
  const href = `/projects/${project.slug}`;

  return (
    <article
      aria-labelledby={titleId}
      className="relative flex flex-col gap-2 rounded border border-subtle bg-paper p-4"
    >
      <div className="flex items-start justify-between gap-2">
        <h2
          id={titleId}
          lang={project.default_language}
          className="min-w-0 font-serif text-xl leading-normal break-words"
        >
          <Link
            href={href}
            data-universe-link={project.id}
            className="inline-flex min-h-11 items-center [overflow-wrap:anywhere] after:absolute after:inset-0 after:content-[''] hover:underline lg:min-h-9"
          >
            {project.title}
          </Link>
        </h2>
        {project.my_role === "owner" ? (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                ref={actionsRef}
                variant="ghost"
                size="icon"
                className="relative z-10 shrink-0"
                aria-label={`Actions for ${project.title}`}
              >
                <MoreHorizontal aria-hidden="true" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem className="min-h-11 lg:min-h-9" onSelect={() => router.push(href)}>
                Open
              </DropdownMenuItem>
              <DropdownMenuItem
                className="min-h-11 lg:min-h-9"
                onSelect={() => void toggleArchive()}
              >
                {archived ? "Unarchive" : "Archive"}
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem
                variant="destructive"
                className="min-h-11 lg:min-h-9"
                onSelect={() => setTrashOpen(true)}
              >
                Move to Trash
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        ) : null}
        {project.my_role === "owner" ? (
          <MoveToTrashDialog
            project={project}
            open={trashOpen}
            onOpenChange={setTrashOpen}
            returnFocusRef={actionsRef}
            onUndoError={onError}
            onTrashed={() => {
              onError(null);
              prepareRemoval(project.id)();
            }}
          />
        ) : null}
      </div>
      {project.subtitle ? (
        <p
          lang={project.default_language}
          className="line-clamp-2 leading-normal break-words text-muted"
        >
          {project.subtitle}
        </p>
      ) : null}
      {archived ? (
        <Badge variant="outline" className="relative z-10">
          Archived
        </Badge>
      ) : null}
      {shown.length > 0 ? (
        <ul aria-label="Genres" className="flex flex-wrap gap-1">
          {shown.map((g) => (
            <li key={g}>
              <Badge variant="secondary" lang={project.default_language}>
                {g}
              </Badge>
            </li>
          ))}
          {more > 0 ? (
            <li>
              <Badge variant="outline" aria-label={`${more} more genres`}>
                +{more}
              </Badge>
            </li>
          ) : null}
        </ul>
      ) : null}
      <p className="mt-auto text-sm text-muted">
        <time
          dateTime={project.updated_at}
          title={absoluteDateTime(project.updated_at, me.timezone)}
        >
          {editedLabel(project.updated_at)}
        </time>
      </p>
    </article>
  );
}

/** Trash view card: not a link (trashed universes answer 404). Restore / Delete forever (owner). */
export function TrashCard({
  project,
  prepareRemoval,
  onError,
}: {
  project: ProjectListItem;
  prepareRemoval: PrepareRemoval;
  onError: (message: string | null) => void;
}) {
  const me = useSession();
  const titleId = useId();
  const lifecycle = useUniverseLifecycle();
  const [purgeOpen, setPurgeOpen] = useState(false);
  const deleteRef = useRef<HTMLButtonElement>(null);

  const restore = async () => {
    const focusNext = prepareRemoval(project.id);
    const error = await lifecycle.restore(project);
    onError(error);
    if (!error) focusNext();
  };

  return (
    <article
      aria-labelledby={titleId}
      className="flex flex-col gap-2 rounded border border-subtle bg-paper p-4"
    >
      <h2
        id={titleId}
        lang={project.default_language}
        className="font-serif text-xl leading-normal break-words"
      >
        {project.title}
      </h2>
      {project.purge_after ? (
        <p className="text-sm text-muted">
          Deletes forever on{" "}
          <time dateTime={project.purge_after}>
            {absoluteDate(project.purge_after, me.timezone)}
          </time>
        </p>
      ) : null}
      {project.my_role === "owner" ? (
        <div className="mt-auto flex flex-wrap gap-2">
          <Button
            variant="outline"
            data-universe-action={project.id}
            aria-label={`Restore ${project.title}`}
            onClick={() => void restore()}
          >
            Restore
          </Button>
          <Button
            variant="outline"
            className="border-conflict-error text-conflict-error"
            ref={deleteRef}
            onClick={() => setPurgeOpen(true)}
          >
            {/* name "Delete {title} forever" built from content: axe wants the visible words in order */}
            Delete<span className="sr-only"> {project.title}</span> forever
          </Button>
          <DeleteForeverDialog
            project={project}
            open={purgeOpen}
            onOpenChange={setPurgeOpen}
            returnFocusRef={deleteRef}
            onDeleted={() => {
              onError(null);
              prepareRemoval(project.id)();
            }}
          />
        </div>
      ) : null}
    </article>
  );
}
