"use client";

import { useState } from "react";
import { toast } from "sonner";
import { errorMessage } from "@/components/ui/ErrorState";
import { RadioGroup, RadioGroupCard } from "@/components/ui/radio-group";
import { applyTheme, useDocumentTheme } from "@/components/ui/ThemeSwitcher";
import { THEMES, TOKENS, type Theme } from "@/styles/tokens";
import { useUpdateMe } from "../api";
import { InlineAlert, PreviewLines, Section } from "./Section";

const LABELS: Record<Theme, string> = { light: "Light", sepia: "Sepia", dark: "Dark" };

/** Theme: applies at once, then saves to the profile (no Save button; contracts/ui.md §5). */
export function AppearanceSection({ saved }: { saved: string }) {
  const update = useUpdateMe();
  const shown = useDocumentTheme();
  const [error, setError] = useState<string | null>(null);
  const current = (shown ?? (THEMES.includes(saved as Theme) ? saved : "light")) as Theme;

  const choose = async (next: Theme) => {
    const previous = current;
    setError(null);
    applyTheme(next);
    try {
      await update.mutateAsync({ preferred_theme: next });
      toast.success("Theme saved");
    } catch (err) {
      applyTheme(previous);
      setError(`Could not save the theme. ${errorMessage(err)}`);
    }
  };

  return (
    <Section title="Appearance">
      <RadioGroup
        aria-label="Theme"
        value={current}
        onValueChange={(t) => void choose(t as Theme)}
        className="flex flex-wrap gap-2"
      >
        {THEMES.map((t) => (
          <RadioGroupCard key={t} value={t}>
            <span
              aria-hidden="true"
              // each swatch shows its own theme's paper and ink (values from the token mirror)
              style={{
                backgroundColor: TOKENS[t]["bg-paper"],
                color: TOKENS[t]["text-primary"],
                borderColor: TOKENS[t]["border-subtle"],
              }}
              className="flex size-6 items-center justify-center rounded border font-serif text-xs"
            >
              A
            </span>
            {LABELS[t]}
          </RadioGroupCard>
        ))}
      </RadioGroup>
      <InlineAlert message={error} />
      <figure
        aria-label="Theme preview"
        className="flex flex-col gap-1 rounded border border-subtle bg-canvas p-3 font-serif leading-[1.75]"
      >
        <PreviewLines />
      </figure>
    </Section>
  );
}
