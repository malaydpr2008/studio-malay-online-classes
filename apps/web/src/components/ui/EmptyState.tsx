import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * Empty state (docs/07-ui-and-information-architecture.md §7): one sentence + at most one primary action.
 * The caller passes the action (a Button or a link) so it can open a dialog or navigate.
 */
export function EmptyState({
  message,
  action,
  className,
}: {
  message: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-start gap-3 rounded-md border border-dashed border-subtle bg-paper p-6",
        className,
      )}
    >
      <p className="leading-[1.75] break-words text-primary">{message}</p>
      {action}
    </div>
  );
}
