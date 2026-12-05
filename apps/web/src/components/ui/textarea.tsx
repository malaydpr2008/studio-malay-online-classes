import * as React from "react";
import { cn } from "@/lib/utils";

function Textarea({ className, ...props }: React.ComponentProps<"textarea">) {
  return (
    <textarea
      data-slot="textarea"
      className={cn(
        "flex field-sizing-content min-h-16 w-full rounded-md border border-subtle bg-paper px-3 py-2 text-base text-primary shadow-xs transition-[color,box-shadow] placeholder:text-muted disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-conflict-error md:text-sm",
        className,
      )}
      {...props}
    />
  );
}

export { Textarea };
