"use client";

import type { Me } from "@studio/api-client";
import { useRef, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/components/ui/ErrorState";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError } from "@/lib/errors";
import { useUpdateMe } from "../api";
import { meFieldError } from "../lib/prefs";
import { InlineAlert, saveButtonClass, saveRowClass, Section } from "./Section";

export function ProfileSection({ me }: { me: Me }) {
  const update = useUpdateMe();
  const [name, setName] = useState(me.display_name);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    const value = name.trim();
    if (!value) {
      setError("Enter a display name.");
      inputRef.current?.focus();
      return;
    }
    if (value.length > 100) {
      setError("Display names can be at most 100 characters.");
      inputRef.current?.focus();
      return;
    }
    setError(null);
    try {
      const saved = await update.mutateAsync({ display_name: value });
      setName(saved.display_name);
      toast.success("Profile saved");
    } catch (err) {
      const field = err instanceof ApiError ? meFieldError(err.fields, "display_name") : undefined;
      if (field) {
        setError(field);
        inputRef.current?.focus();
      } else setFormError(errorMessage(err));
    }
  };

  return (
    <Section title="Profile">
      <form method="post" noValidate onSubmit={(e) => void save(e)} className="flex flex-col gap-4">
        <div className="flex flex-col gap-2">
          <Label htmlFor="display-name">Display name</Label>
          <Input
            id="display-name"
            ref={inputRef}
            value={name}
            maxLength={100}
            autoComplete="name"
            aria-required="true"
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? "display-name-error" : undefined}
            onChange={(e) => setName(e.target.value)}
          />
          {error ? (
            <p id="display-name-error" className="text-sm text-conflict-error">
              {error}
            </p>
          ) : null}
        </div>
        <InlineAlert message={formError} />
        <div className={saveRowClass}>
          <Button type="submit" className={saveButtonClass}>
            {update.isPending ? "Saving…" : "Save profile"}
          </Button>
        </div>
      </form>
    </Section>
  );
}
