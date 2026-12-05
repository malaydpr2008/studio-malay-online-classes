"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/components/ui/ErrorState";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ApiError } from "@/lib/errors";
import { useStoreUniverse, useUpdateUniverse, type Project, type ProjectUpdate } from "../api";
import { docToText, textToDoc } from "../lib/description";
import { GenresInput } from "./GenresInput";

/** The form's fields (description as text; contracts/ui.md §7 General). */
export type GeneralValues = {
  title: string;
  subtitle: string;
  slug: string;
  description: string;
  genres: string[];
  default_language: string;
};
type Field = keyof GeneralValues;
const FIELDS: Field[] = ["title", "subtitle", "slug", "description", "genres", "default_language"];

export const LANGUAGES = [
  { value: "en", label: "English (en)" },
  { value: "hi", label: "Hindi (hi)" },
  { value: "en-IN", label: "English – India (en-IN)" },
];
export const SLUG_PATTERN = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
export const ARCHIVED_MESSAGE = "This universe is archived. Unarchive it to make changes.";

export function valuesFrom(project: Project): GeneralValues {
  return {
    title: project.title,
    subtitle: project.subtitle,
    slug: project.slug,
    description: docToText(project.description_json),
    genres: [...project.genres],
    default_language: project.default_language,
  };
}

function same(a: GeneralValues[Field], b: GeneralValues[Field]): boolean {
  return Array.isArray(a) && Array.isArray(b) ? a.join("\u0000") === b.join("\u0000") : a === b;
}

/** Pure: the fields the user changed since `base`. */
export function changedFields(values: GeneralValues, base: GeneralValues): Field[] {
  return FIELDS.filter((f) => !same(values[f], base[f]));
}

/** Pure: PATCH body for the changed fields (description → rich-text doc). */
export function patchBody(values: GeneralValues, fields: Field[]): Omit<ProjectUpdate, "revision"> {
  const body: Omit<ProjectUpdate, "revision"> = {};
  for (const f of fields) {
    if (f === "description") body.description_json = textToDoc(values.description);
    else if (f === "genres") body.genres = values.genres;
    else body[f] = values[f];
  }
  return body;
}

/**
 * Pure: "Reload" after a conflict (contracts/ui.md §7). Fields the user changed keep their text and
 * get a "Saved elsewhere" note when the server value differs; the others take the server value.
 */
export function mergeAfterConflict(
  values: GeneralValues,
  oldBase: GeneralValues,
  server: GeneralValues,
): { values: GeneralValues; notes: Partial<Record<Field, string>>; changed: Field[] } {
  const changed = changedFields(values, oldBase);
  const next = { ...server };
  const notes: Partial<Record<Field, string>> = {};
  for (const f of changed) {
    (next as Record<Field, unknown>)[f] = values[f];
    if (!same(values[f], server[f])) {
      const v = server[f];
      notes[f] = Array.isArray(v) ? v.join(", ") || "(none)" : v || "(empty)";
    }
  }
  return { values: next, notes, changed };
}

const FIELD_ERROR_KEYS: Record<string, Field> = {
  title: "title",
  subtitle: "subtitle",
  slug: "slug",
  description_json: "description",
  genres: "genres",
  default_language: "default_language",
};

/** Settings → General form (owner, not archived). */
export function ProjectGeneralForm({
  project,
  onArchived,
}: {
  project: Project;
  onArchived: () => void;
}) {
  const router = useRouter();
  const update = useUpdateUniverse();
  const store = useStoreUniverse();
  const [base, setBase] = useState<GeneralValues>(() => valuesFrom(project));
  const [revision, setRevision] = useState(project.revision);
  const [values, setValues] = useState<GeneralValues>(() => valuesFrom(project));
  const [errors, setErrors] = useState<Partial<Record<Field, string>>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [notes, setNotes] = useState<Partial<Record<Field, string>>>({});
  const [conflict, setConflict] = useState<{ current: Project; fields: Field[] } | null>(null);
  const formRef = useRef<HTMLFormElement>(null);
  const reloadRef = useRef<HTMLButtonElement>(null);
  const lang = values.default_language || project.default_language;

  useEffect(() => {
    if (conflict) reloadRef.current?.focus();
  }, [conflict]);

  // Ctrl/Cmd+S saves while focus is inside the form (contracts/ui.md §7)
  const submitRef = useRef<() => void>(() => undefined);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.key.toLowerCase() !== "s") return;
      if (!formRef.current?.contains(document.activeElement)) return;
      e.preventDefault();
      submitRef.current();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  const set = <F extends Field>(field: F, value: GeneralValues[F]) =>
    setValues((v) => ({ ...v, [field]: value }));

  const focusField = (field: Field) => {
    const el = formRef.current?.querySelector<HTMLElement>(`[data-field="${field}"]`);
    el?.focus();
  };

  const clientErrors = (v: GeneralValues): Partial<Record<Field, string>> => {
    const e: Partial<Record<Field, string>> = {};
    if (!v.title.trim()) e.title = "Enter a title.";
    else if (v.title.length > 300) e.title = "Titles can be at most 300 characters.";
    if (v.subtitle.length > 300) e.subtitle = "Subtitles can be at most 300 characters.";
    if (!SLUG_PATTERN.test(v.slug) || v.slug.length > 64)
      e.slug = "Use only lowercase letters, numbers and hyphens.";
    return e;
  };

  const save = async (fields: Field[], rev: number) => {
    setFormError(null);
    if (fields.length === 0) {
      toast.success("Changes saved");
      return;
    }
    const oldSlug = project.slug;
    try {
      const saved = await update.mutateAsync({
        id: project.id,
        revision: rev,
        changes: patchBody(values, fields),
        oldSlug,
      });
      const fresh = valuesFrom(saved);
      setBase(fresh);
      setValues(fresh);
      setRevision(saved.revision);
      setNotes({});
      setConflict(null);
      toast.success("Changes saved");
      if (saved.slug !== oldSlug) router.replace(`/projects/${saved.slug}/settings/general`);
    } catch (error) {
      if (error instanceof ApiError && error.code === "revision_conflict" && error.current) {
        setConflict({ current: error.current as Project, fields });
        return;
      }
      if (error instanceof ApiError && error.code === "project_archived") {
        setFormError(ARCHIVED_MESSAGE);
        onArchived();
        return;
      }
      if (error instanceof ApiError && Object.keys(error.fields).length > 0) {
        const next: Partial<Record<Field, string>> = {};
        for (const [key, messages] of Object.entries(error.fields)) {
          const field = FIELD_ERROR_KEYS[key.split(".")[0] ?? key];
          if (field && messages[0]) next[field] = messages[0];
        }
        if (error.code === "slug_taken")
          next.slug = "This address is already used by another of your universes.";
        setErrors(next);
        const first = FIELDS.find((f) => next[f]);
        if (first) focusField(first);
        else setFormError(errorMessage(error));
        return;
      }
      if (error instanceof ApiError && error.code === "slug_taken") {
        setErrors({ slug: "This address is already used by another of your universes." });
        focusField("slug");
        return;
      }
      setFormError(errorMessage(error));
    }
  };

  const submit = () => {
    const e = clientErrors(values);
    setErrors(e);
    const first = FIELDS.find((f) => e[f]);
    if (first) {
      focusField(first);
      return;
    }
    void save(changedFields(values, base), revision);
  };

  useEffect(() => {
    submitRef.current = submit;
  });

  const reload = () => {
    if (!conflict) return;
    const server = valuesFrom(conflict.current);
    const merged = mergeAfterConflict(values, base, server);
    store(conflict.current);
    setBase(server);
    setValues(merged.values);
    setNotes(merged.notes);
    setRevision(conflict.current.revision);
    setConflict(null);
    const first = merged.changed[0];
    if (first) setTimeout(() => focusField(first), 0);
  };

  const overwrite = () => {
    if (!conflict) return;
    void save(conflict.fields, conflict.current.revision);
  };

  const fieldProps = (field: Field, helpId?: string) => ({
    "data-field": field,
    "aria-invalid": errors[field] ? (true as const) : undefined,
    "aria-describedby":
      [helpId, errors[field] ? `${field}-error` : null, notes[field] ? `${field}-note` : null]
        .filter(Boolean)
        .join(" ") || undefined,
  });

  const below = (field: Field) => (
    <>
      {errors[field] ? (
        <p id={`${field}-error`} className="text-sm text-conflict-error">
          {errors[field]}
        </p>
      ) : null}
      {notes[field] ? (
        <p id={`${field}-note`} className="text-sm break-words text-muted">
          Saved elsewhere: {notes[field]}
        </p>
      ) : null}
    </>
  );

  const knownLanguage = LANGUAGES.some((l) => l.value === values.default_language);
  const row = "flex flex-col gap-2 lg:grid lg:grid-cols-[10rem_1fr] lg:items-start lg:gap-4";

  return (
    <form
      ref={formRef}
      method="post"
      noValidate
      className="flex flex-col gap-6"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <div className={row}>
        <Label htmlFor="general-title" className="lg:pt-2">
          Title
        </Label>
        <div className="flex flex-col gap-1">
          <Input
            id="general-title"
            lang={lang}
            value={values.title}
            maxLength={300}
            aria-required="true"
            onChange={(e) => set("title", e.target.value)}
            {...fieldProps("title")}
          />
          {below("title")}
        </div>
      </div>

      <div className={row}>
        <Label htmlFor="general-subtitle" className="lg:pt-2">
          Subtitle
        </Label>
        <div className="flex flex-col gap-1">
          <Input
            id="general-subtitle"
            lang={lang}
            value={values.subtitle}
            maxLength={300}
            onChange={(e) => set("subtitle", e.target.value)}
            {...fieldProps("subtitle")}
          />
          {below("subtitle")}
        </div>
      </div>

      <div className={row}>
        <Label htmlFor="general-slug" className="lg:pt-2">
          Address
        </Label>
        <div className="flex flex-col gap-1">
          <div className="flex flex-wrap items-center gap-x-1 gap-y-1">
            <span className="text-sm text-muted">/projects/</span>
            <Input
              id="general-slug"
              className="min-w-0 flex-1 basis-48 font-mono"
              value={values.slug}
              maxLength={64}
              autoComplete="off"
              spellCheck={false}
              onChange={(e) => set("slug", e.target.value)}
              {...fieldProps("slug", "slug-help")}
            />
          </div>
          <p id="slug-help" className="text-sm text-muted">
            Lowercase letters, numbers and hyphens. Old links stop working.
          </p>
          <p className="text-sm break-all text-muted">
            Your universe will be at /projects/{values.slug}.
          </p>
          {below("slug")}
        </div>
      </div>

      <div className={row} id="description">
        <Label htmlFor="general-description" className="lg:pt-2">
          Description
        </Label>
        <div className="flex flex-col gap-1">
          <Textarea
            id="general-description"
            lang={lang}
            rows={8}
            className="leading-[1.75]"
            value={values.description}
            onChange={(e) => set("description", e.target.value)}
            {...fieldProps("description", "description-help")}
          />
          <p id="description-help" className="text-sm text-muted">
            Separate paragraphs with a blank line.
          </p>
          {below("description")}
        </div>
      </div>

      <fieldset className={row}>
        <legend className="sr-only">Genres</legend>
        <span aria-hidden="true" className="text-sm font-medium lg:pt-2">
          Genres
        </span>
        <div className="flex flex-col gap-1" data-field="genres" tabIndex={-1}>
          <GenresInput
            value={values.genres}
            onChange={(g) => set("genres", g)}
            lang={lang}
            serverError={errors.genres}
          />
          {notes.genres ? (
            <p className="text-sm break-words text-muted">Saved elsewhere: {notes.genres}</p>
          ) : null}
        </div>
      </fieldset>

      <div className={row}>
        <Label htmlFor="general-language" className="lg:pt-2">
          Default language
        </Label>
        <div className="flex flex-col gap-1">
          <Select value={values.default_language} onValueChange={(v) => set("default_language", v)}>
            <SelectTrigger
              id="general-language"
              className="w-full sm:w-72"
              {...fieldProps("default_language")}
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {LANGUAGES.map((l) => (
                <SelectItem key={l.value} value={l.value} className="min-h-11 lg:min-h-9">
                  {l.label}
                </SelectItem>
              ))}
              {!knownLanguage && values.default_language ? (
                <SelectItem value={values.default_language} className="min-h-11 lg:min-h-9">
                  Other ({values.default_language})
                </SelectItem>
              ) : null}
            </SelectContent>
          </Select>
          {below("default_language")}
        </div>
      </div>

      {conflict ? (
        <div
          role="alert"
          aria-label="Changed elsewhere"
          className="flex flex-wrap items-center gap-3 rounded border border-conflict-warning bg-panel p-3 text-sm"
        >
          <span>Changed elsewhere —</span>
          <Button ref={reloadRef} type="button" variant="outline" onClick={reload}>
            Reload
          </Button>
          <span className="text-muted">(your edits are kept in the form)</span>
          <Button type="button" variant="outline" onClick={overwrite}>
            Overwrite with mine
          </Button>
        </div>
      ) : null}
      <div role="alert" className={formError ? "text-sm text-conflict-error" : undefined}>
        {formError}
      </div>
      <div className="flex justify-end">
        <Button type="submit" className="w-full sm:w-auto">
          {update.isPending ? "Saving…" : "Save changes"}
        </Button>
      </div>
    </form>
  );
}

/** Read-only view of the same values (archived universe or a role that can't edit). */
export function ProjectGeneralReadOnly({ project }: { project: Project }) {
  const v = valuesFrom(project);
  const language = LANGUAGES.find((l) => l.value === v.default_language)?.label;
  const rows: [string, React.ReactNode][] = [
    ["Title", v.title],
    ["Subtitle", v.subtitle || "—"],
    ["Address", `/projects/${v.slug}`],
    ["Description", v.description || "—"],
    ["Genres", v.genres.length ? v.genres.join(", ") : "—"],
    ["Default language", language ?? `Other (${v.default_language})`],
  ];
  return (
    <dl className="grid grid-cols-1 gap-x-4 gap-y-2 lg:grid-cols-[10rem_1fr]">
      {rows.map(([term, value]) => (
        <div key={term} className="contents">
          <dt className="text-sm font-medium text-muted">{term}</dt>
          <dd
            lang={
              term === "Default language" || term === "Address" ? undefined : v.default_language
            }
            className="mb-2 leading-[1.75] break-words whitespace-pre-line lg:mb-0"
          >
            {value}
          </dd>
        </div>
      ))}
    </dl>
  );
}
