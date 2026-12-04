import { useId, type ReactNode } from "react";

/** One /me section: `<section aria-labelledby>` on a paper card with an h2 (contracts/ui.md §5). */
export function Section({ title, children }: { title: string; children: ReactNode }) {
  const id = useId();
  return (
    <section
      aria-labelledby={id}
      className="flex flex-col gap-4 rounded-md border border-subtle bg-paper p-4 sm:p-6"
    >
      <h2 id={id} className="font-serif text-xl leading-normal">
        {title}
      </h2>
      {children}
    </section>
  );
}

/** Inline error under a field or a section (toasts are never the only place). */
export function InlineAlert({ id, message }: { id?: string; message: string | null }) {
  return (
    <div id={id} role="alert" className={message ? "text-sm text-conflict-error" : undefined}>
      {message}
    </div>
  );
}

/** The two preview lines (English + Devanagari) used by Appearance and Editor. */
export function PreviewLines() {
  return (
    <>
      <p>The monsoon reached Devgarh at dusk.</p>
      <p>
        <span lang="hi">देवगढ़ में साँझ ढले मानसून पहुँचा।</span>
      </p>
    </>
  );
}

export const saveRowClass = "flex justify-end";
export const saveButtonClass = "w-full sm:w-auto";
