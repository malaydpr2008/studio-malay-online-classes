import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";
import { Slot } from "radix-ui";

const badgeVariants = cva(
  "inline-flex w-fit shrink-0 items-center justify-center gap-1 overflow-hidden rounded-full border border-transparent px-2 py-0.5 text-xs leading-normal font-medium whitespace-nowrap transition-[color,box-shadow] aria-invalid:border-conflict-error [&>svg]:pointer-events-none [&>svg]:size-3",
  {
    variants: {
      variant: {
        default: "bg-accent text-on-accent [a&]:hover:bg-accent/90",
        secondary: "bg-panel text-primary [a&]:hover:bg-panel/90",
        destructive: "bg-conflict-error text-on-accent [a&]:hover:bg-conflict-error/90",
        outline: "border-subtle text-primary [a&]:hover:bg-panel",
        ghost: "text-primary [a&]:hover:bg-panel",
        link: "text-accent underline-offset-4 [a&]:hover:underline",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

function Badge({
  className,
  variant = "default",
  asChild = false,
  ...props
}: React.ComponentProps<"span"> & VariantProps<typeof badgeVariants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot.Root : "span";

  return (
    <Comp
      data-slot="badge"
      data-variant={variant}
      className={cn(badgeVariants({ variant }), className)}
      {...props}
    />
  );
}

export { Badge, badgeVariants };
