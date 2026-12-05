import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

// Class joiner for the shadcn/ui primitives (docs/guides/03-frontend-playbook.md §2.1 step 2).
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
