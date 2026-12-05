import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * Read-only notice (docs/07 §7; contracts/ui.md §0): archived universe or reader role. Edit controls are
 * hidden by the screen, not just disabled; this only explains why. Optional action, e.g. "Unarchive".
 */
export function ReadOnlyNotice({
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
      role="status"
      className={cn(
        "flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-subtle bg-panel px-4 py-2 text-sm text-primary",
        className,
      )}
    >
      <p className="break-words">{message}</p>
      {action}
    </div>
  );
}
