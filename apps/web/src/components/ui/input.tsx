import * as React from "react";
import { cn } from "@/lib/utils";

function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <input
      type={type}
      data-slot="input"
      className={cn(
        "min-h-11 w-full min-w-0 rounded-md border border-subtle bg-paper px-3 py-1 text-base text-primary shadow-xs transition-[color,box-shadow] selection:bg-accent selection:text-on-accent file:inline-flex file:h-7 file:border-0 file:bg-transparent file:text-sm file:font-medium file:text-primary placeholder:text-muted disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 md:text-sm lg:min-h-9",
        "aria-invalid:border-conflict-error",
        className,
      )}
      {...props}
    />
  );
}

export { Input };
