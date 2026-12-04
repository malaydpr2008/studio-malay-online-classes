"use client";

import { forwardRef, type ReactNode } from "react";
import { cn } from "@/lib/utils";

/** The centred card of every sign-in screen; its h1 can take focus (step changes, §2 Focus). */
export const AuthCard = forwardRef<
  HTMLHeadingElement,
  { title: string; children: ReactNode; eyebrow?: string; className?: string }
>(function AuthCard({ title, children, eyebrow, className }, ref) {
  return (
    <section
      className={cn("w-full max-w-sm rounded border border-subtle bg-paper p-6", className)}
      aria-labelledby="auth-card-title"
    >
      {eyebrow ? <p className="mb-1 text-sm text-muted">{eyebrow}</p> : null}
      <h1
        id="auth-card-title"
        ref={ref}
        tabIndex={-1}
        className="mb-4 font-serif text-2xl leading-normal break-words"
      >
        {title}
      </h1>
      <div className="flex flex-col gap-4">{children}</div>
    </section>
  );
});

/** Inline error above the buttons (contracts/ui.md §0 Forms). Always mounted, so it is announced. */
export function FormAlert({ message, id }: { message: string | null; id?: string }) {
  return (
    <div
      id={id}
      role="alert"
      className={message ? "text-sm leading-normal text-conflict-error" : undefined}
    >
      {message}
    </div>
  );
}

/** Status message (e.g. "Your session ended."). */
export function FormStatus({ message }: { message: string }) {
  return (
    <p role="status" className="rounded border border-subtle bg-panel p-3 text-sm leading-normal">
      {message}
    </p>
  );
}
