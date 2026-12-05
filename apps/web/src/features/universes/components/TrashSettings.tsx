"use client";

import Link from "next/link";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorState } from "@/components/ui/ErrorState";
import { Skeleton } from "@/components/ui/skeleton";
import { useUniverseTrash, type Project } from "../api";
import { trashDays } from "./UniverseActions";

/** Settings → Trash (contracts/ui.md §7): this universe's trashed things (none yet in Slice 001). */
export function TrashSettings({ project }: { project: Project }) {
  const query = useUniverseTrash(project.id);
  return (
    <section aria-labelledby="trash-heading" className="flex flex-col gap-4">
      <h2 id="trash-heading" className="font-serif text-2xl leading-normal">
        Trash
      </h2>
      {query.isPending ? (
        <div aria-busy="true" className="flex flex-col gap-3">
          <span className="sr-only">Loading Trash</span>
          {Array.from({ length: 3 }, (_, i) => (
            <Skeleton key={i} className="h-12" />
          ))}
        </div>
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : query.data.length === 0 ? (
        <EmptyState
          message={`Trash is empty. Things you delete in this universe stay here for ${trashDays(project)} days.`}
          action={
            <Link
              href={`/projects/${project.slug}`}
              className="inline-flex min-h-11 items-center text-accent underline-offset-4 hover:underline lg:min-h-9"
            >
              Back to overview
            </Link>
          }
        />
      ) : (
        <ul className="flex flex-col gap-2">
          {query.data.map((item) => (
            <li
              key={`${item.kind}-${item.id}`}
              className="rounded border border-subtle bg-paper px-3 py-2 break-words"
            >
              {item.title}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
