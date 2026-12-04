"use client";

import { MoreHorizontal } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useSession } from "@/components/shell/SessionGate";
import type { ProjectListItem } from "../api";
import { absoluteDate, absoluteDateTime, editedLabel, visibleGenres } from "../lib/format";

/** Active/Archived card (contracts/ui.md §4 UniverseCard): the title is a stretched link. */
export function UniverseCard({
  project,
  archivedView,
}: {
  project: ProjectListItem;
  archivedView: boolean;
}) {
  const me = useSession();
  const router = useRouter();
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
            className="inline-flex min-h-11 items-center after:absolute after:inset-0 after:content-[''] hover:underline lg:min-h-9"
          >
            {project.title}
          </Link>
        </h2>
        {project.my_role === "owner" ? (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="relative z-10 shrink-0"
                aria-label={`Actions for ${project.title}`}
              >
                <MoreHorizontal aria-hidden="true" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              {/* Archive / Unarchive / Move to Trash come with Slice 001 US4 (T054) */}
              <DropdownMenuItem className="min-h-11 lg:min-h-9" onSelect={() => router.push(href)}>
                Open
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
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
      {archivedView || project.archived_at ? (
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

/** Trash view card: not a link (trashed universes answer 404). Restore / Delete forever: US4. */
export function TrashCard({ project }: { project: ProjectListItem }) {
  const me = useSession();
  const titleId = useId();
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
    </article>
  );
}
