"use client";

import { RadioGroup as RadioGroupPrimitive } from "radix-ui";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

/**
 * A radio group whose options are whole cards (44-px targets at 360 px; contracts/ui.md §5 Theme and
 * Page width). Arrow keys move between options (Radix).
 */
export function OptionCards<T extends string>({
  label,
  value,
  onChange,
  options,
  className,
}: {
  label: string;
  value: T;
  onChange: (value: T) => void;
  options: { value: T; label: string; extra?: ReactNode; theme?: string }[];
  className?: string;
}) {
  return (
    <RadioGroupPrimitive.Root
      aria-label={label}
      value={value}
      onValueChange={(v) => onChange(v as T)}
      className={cn("flex flex-wrap gap-2", className)}
    >
      {options.map((o) => (
        <RadioGroupPrimitive.Item
          key={o.value}
          value={o.value}
          className="flex min-h-11 items-center gap-2 rounded border border-subtle bg-paper px-3 text-sm text-primary hover:bg-panel data-[state=checked]:border-accent data-[state=checked]:font-semibold lg:min-h-9"
        >
          <span
            aria-hidden="true"
            className="flex size-4 items-center justify-center rounded-full border border-subtle bg-paper"
          >
            <RadioGroupPrimitive.Indicator className="size-2 rounded-full bg-accent" />
          </span>
          {o.extra}
          {o.label}
        </RadioGroupPrimitive.Item>
      ))}
    </RadioGroupPrimitive.Root>
  );
}
