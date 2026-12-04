"use client";

import { absoluteDate, absoluteDateTime, editedLabel, roleLabel } from "@/features/universes";
import { useSession } from "./SessionGate";
import { useUniverse } from "./UniverseContext";

/** Inspector "Details" (contracts/ui.md §6). */
export function InspectorDetails({
  headingId,
  heading = true,
}: {
  headingId?: string;
  heading?: boolean;
}) {
  const { project } = useUniverse();
  const me = useSession();
  const rows: [string, React.ReactNode][] = [
    ["Your role", roleLabel(project.my_role)],
    [
      "Address",
      <span key="a" className="break-all">
        /projects/{project.slug}
      </span>,
    ],
    ["Language", project.default_language],
    [
      "Created",
      <time
        key="c"
        dateTime={project.created_at}
        title={absoluteDateTime(project.created_at, me.timezone)}
      >
        {absoluteDate(project.created_at, me.timezone)}
      </time>,
    ],
    [
      "Last edited",
      <time
        key="e"
        dateTime={project.updated_at}
        title={absoluteDateTime(project.updated_at, me.timezone)}
      >
        {editedLabel(project.updated_at).replace(/^Edited /, "")}
      </time>,
    ],
  ];
  return (
    <div className="flex flex-col gap-3">
      {heading ? (
        <h2 id={headingId} className="font-serif text-lg leading-normal">
          Details
        </h2>
      ) : null}
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-2 text-sm">
        {rows.map(([term, value]) => (
          <div key={term} className="contents">
            <dt className="text-muted">{term}</dt>
            <dd className="min-w-0 break-words">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
