"use client";

import {
  CircleCheckIcon,
  InfoIcon,
  Loader2Icon,
  OctagonXIcon,
  TriangleAlertIcon,
} from "lucide-react";
import { Toaster as Sonner, type ToasterProps } from "sonner";

import { useDocumentTheme } from "@/components/ui/ThemeSwitcher";

// No next-themes (playbook §2.1 special cases): the theme lives on <html data-theme>, owned by
// ThemeSwitcher. Sonner only knows light/dark, so Sepia uses its light base; the colours below come
// from our tokens either way. Sonner injects its own unlayered CSS, so the token colours go in through
// its --normal-* variables as well as the token classes.
const Toaster = ({ toastOptions, ...props }: ToasterProps) => {
  const theme = useDocumentTheme();

  return (
    <Sonner
      theme={theme === "dark" ? "dark" : "light"}
      className="toaster group"
      icons={{
        success: <CircleCheckIcon className="size-4" />,
        info: <InfoIcon className="size-4" />,
        warning: <TriangleAlertIcon className="size-4" />,
        error: <OctagonXIcon className="size-4" />,
        loading: <Loader2Icon className="size-4 animate-spin" />,
      }}
      style={
        {
          "--normal-bg": "var(--bg-paper)",
          "--normal-text": "var(--text-primary)",
          "--normal-border": "var(--border-subtle)",
          "--border-radius": "0.375rem",
        } as React.CSSProperties
      }
      toastOptions={{
        // contracts/ui.md §0 Toasts: 5 s (callers pass 8 s when the toast has an Undo action)
        duration: 5000,
        ...toastOptions,
        classNames: {
          toast: "bg-paper text-primary border-subtle font-sans",
          title: "text-primary",
          description: "text-muted",
          actionButton: "bg-accent text-on-accent",
          cancelButton: "bg-panel text-primary",
          ...toastOptions?.classNames,
        },
      }}
      {...props}
    />
  );
};

export { Toaster };
