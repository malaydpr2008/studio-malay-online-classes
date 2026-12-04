"use client";

import { Plus } from "lucide-react";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { errorMessage } from "@/components/ui/ErrorState";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError, fieldError } from "@/lib/errors";
import { newId } from "@/lib/ids";
import { useCreateUniverse } from "../api";

const MAX_TITLE = 300;

/** "New universe" dialog (contracts/ui.md §4). */
export function NewUniverseDialog({ triggerLabel = "New universe" }: { triggerLabel?: string }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [fieldErr, setFieldErr] = useState<string | null>(null);
  const [formErr, setFormErr] = useState<string | null>(null);
  // made when the dialog opens and reused on retries, so a retry never makes a second universe
  const idRef = useRef<string>("");
  const createdRef = useRef<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const create = useCreateUniverse();

  const onOpenChange = (next: boolean) => {
    if (next) {
      idRef.current = newId();
      createdRef.current = null;
      setTitle("");
      setFieldErr(null);
      setFormErr(null);
      create.reset();
    }
    setOpen(next);
  };

  const fail = (message: string, field: boolean) => {
    if (field) setFieldErr(message);
    else setFormErr(message);
    inputRef.current?.focus();
  };

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setFieldErr(null);
    setFormErr(null);
    const value = title.trim();
    if (!value) return fail("Enter a title.", true);
    if (value.length > MAX_TITLE) return fail("Titles can be at most 300 characters.", true);
    try {
      const project = await create.mutateAsync({ id: idRef.current, title: value });
      createdRef.current = project.id;
      setOpen(false);
      toast.success("Universe created", {
        action: { label: "Open", onClick: () => router.push(`/projects/${project.slug}`) },
      });
    } catch (error) {
      const message = fieldError(error, "title");
      if (message) return fail(message, true);
      if (error instanceof ApiError && error.fields.id)
        return fail(error.fields.id[0] ?? "", false);
      fail(errorMessage(error), false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogTrigger asChild>
        <Button>
          <Plus aria-hidden="true" />
          {triggerLabel}
        </Button>
      </DialogTrigger>
      <DialogContent
        onCloseAutoFocus={(event) => {
          const id = createdRef.current;
          if (!id) return;
          // focus the new card's title link (it is rendered by the list update)
          event.preventDefault();
          const focusCard = (tries: number) => {
            const link = document.querySelector<HTMLElement>(`[data-universe-link="${id}"]`);
            if (link) link.focus();
            else if (tries > 0) setTimeout(() => focusCard(tries - 1), 50);
          };
          focusCard(20);
        }}
      >
        <DialogHeader>
          <DialogTitle>New universe</DialogTitle>
          <DialogDescription className="sr-only">Give your new universe a title.</DialogDescription>
        </DialogHeader>
        <form method="post" onSubmit={onSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="new-universe-title">Title</Label>
            <Input
              id="new-universe-title"
              ref={inputRef}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={MAX_TITLE}
              aria-required="true"
              // eslint-disable-next-line jsx-a11y/no-autofocus -- contracts/ui.md §4: autofocus
              autoFocus
              aria-invalid={fieldErr ? true : undefined}
              aria-describedby={
                fieldErr
                  ? "new-universe-title-error new-universe-title-help"
                  : "new-universe-title-help"
              }
            />
            <p id="new-universe-title-help" className="text-sm text-muted">
              You can change it later.
            </p>
            {fieldErr ? (
              <p id="new-universe-title-error" className="text-sm text-conflict-error">
                {fieldErr}
              </p>
            ) : null}
          </div>
          <div role="alert" className={formErr ? "text-sm text-conflict-error" : undefined}>
            {formErr}
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">{create.isPending ? "Saving…" : "Create"}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
