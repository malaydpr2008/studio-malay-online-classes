"use client";

import { X } from "lucide-react";
import { useId, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export const MAX_GENRES = 30;
export const MAX_GENRE_LENGTH = 40;

/** Pure: the error for adding `raw` to `genres`, or the value to add (contracts/ui.md §7 Genres). */
export function checkGenre(
  raw: string,
  genres: readonly string[],
): { value: string } | { error: string } | null {
  const value = raw.trim().toLowerCase();
  if (!value) return null;
  if (value.length > MAX_GENRE_LENGTH) return { error: "Genres can be at most 40 characters." };
  if (genres.includes(value)) return { error: "Already added." };
  if (genres.length >= MAX_GENRES) return { error: "Up to 30 genres." };
  return { value };
}

/** Genre chips + "Add a genre" (Enter or comma adds; no Backspace deletion). */
export function GenresInput({
  value,
  onChange,
  lang,
  serverError,
  describedBy,
}: {
  value: string[];
  onChange: (next: string[]) => void;
  lang?: string;
  serverError?: string;
  describedBy?: string;
}) {
  const inputId = useId();
  const errorId = useId();
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [announce, setAnnounce] = useState("");
  const shownError = error ?? serverError ?? null;

  const add = () => {
    const result = checkGenre(draft, value);
    if (!result) return;
    if ("error" in result) {
      setError(result.error);
      return;
    }
    onChange([...value, result.value]);
    setDraft("");
    setError(null);
    setAnnounce(`Added ${result.value}`);
  };

  return (
    <div className="flex flex-col gap-2">
      {value.length > 0 ? (
        <ul aria-label="Genres" className="flex flex-wrap gap-2">
          {value.map((g) => (
            <li key={g}>
              <Badge
                variant="secondary"
                className="max-w-full gap-0 py-0 pr-0 text-sm whitespace-normal"
                lang={lang}
              >
                <span className="min-w-0 [overflow-wrap:anywhere]">{g}</span>
                <button
                  type="button"
                  aria-label={`Remove genre ${g}`}
                  className="inline-flex size-11 items-center justify-center rounded-full hover:bg-paper lg:size-7"
                  onClick={() => {
                    onChange(value.filter((x) => x !== g));
                    setAnnounce(`Removed ${g}`);
                  }}
                >
                  <X aria-hidden="true" className="size-3.5" />
                </button>
              </Badge>
            </li>
          ))}
        </ul>
      ) : null}
      <Label htmlFor={inputId} className="sr-only">
        Add a genre
      </Label>
      <Input
        id={inputId}
        value={draft}
        lang={lang}
        placeholder="Add a genre and press Enter"
        aria-invalid={shownError ? true : undefined}
        aria-describedby={
          [describedBy, shownError ? errorId : null].filter(Boolean).join(" ") || undefined
        }
        onChange={(e) => {
          const next = e.target.value;
          if (next.endsWith(",")) {
            setDraft(next.slice(0, -1));
            // add on the next tick with the trimmed text
            const result = checkGenre(next.slice(0, -1), value);
            if (result && "value" in result) {
              onChange([...value, result.value]);
              setDraft("");
              setError(null);
              setAnnounce(`Added ${result.value}`);
            } else if (result) setError(result.error);
            return;
          }
          setDraft(next);
          setError(null);
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            add();
          }
        }}
      />
      {shownError ? (
        <p id={errorId} className="text-sm text-conflict-error">
          {shownError}
        </p>
      ) : null}
      <p role="status" className="sr-only">
        {announce}
      </p>
    </div>
  );
}
