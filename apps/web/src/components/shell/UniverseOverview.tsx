"use client";

import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { descriptionParagraphs } from "@/features/universes";
import { useUniverse } from "./UniverseContext";

const linkClass =
  "inline-flex min-h-11 items-center self-start text-accent underline-offset-4 hover:underline lg:min-h-9";

/** Main area of `/projects/{slug}` in Slice 001 (contracts/ui.md §6 Main). */
export function UniverseOverview() {
  const { project, canEdit } = useUniverse();
  const lang = project.default_language;
  const paragraphs = descriptionParagraphs(project.description_text);
  const base = `/projects/${project.slug}`;

  return (
    <article className="flex max-w-prose flex-col gap-4">
      <h1 lang={lang} className="font-serif text-3xl leading-normal break-words">
        {project.title}
      </h1>
      {project.subtitle ? (
        <p lang={lang} className="text-lg leading-normal break-words text-muted">
          {project.subtitle}
        </p>
      ) : null}
      {project.genres.length > 0 ? (
        <ul aria-label="Genres" className="flex flex-wrap gap-1">
          {project.genres.map((g) => (
            <li key={g}>
              <Badge variant="secondary" lang={lang}>
                {g}
              </Badge>
            </li>
          ))}
        </ul>
      ) : null}
      {paragraphs.length > 0 ? (
        <div className="flex flex-col gap-3">
          {paragraphs.map((p, i) => (
            <p key={i} lang={lang} className="leading-[1.75] break-words whitespace-pre-line">
              {p}
            </p>
          ))}
        </div>
      ) : (
        <div className="flex flex-col gap-1">
          <p className="text-muted">No description yet.</p>
          {canEdit ? (
            <Link href={`${base}/settings/general#description`} className={linkClass}>
              Add a description
            </Link>
          ) : null}
        </div>
      )}
      <Link href={`${base}/settings/general`} className={linkClass}>
        Universe settings
      </Link>
    </article>
  );
}
