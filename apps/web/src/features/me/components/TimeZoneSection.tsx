"use client";

import { Check, ChevronsUpDown } from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Command, CommandInput, CommandItem, CommandList } from "@/components/ui/command";
import { errorMessage } from "@/components/ui/ErrorState";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { ApiError } from "@/lib/errors";
import { useUpdateMe } from "../api";
import {
  browserTimeZone,
  filterTimeZones,
  meFieldError,
  supportedTimeZones,
  timeZoneList,
} from "../lib/prefs";
import { InlineAlert, saveButtonClass, saveRowClass, Section } from "./Section";

/** Time zone combobox (popover + command; contracts/ui.md §5). */
export function TimeZoneSection({ saved }: { saved: string }) {
  const update = useUpdateMe();
  const [value, setValue] = useState(saved);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const zones = useMemo(() => timeZoneList(supportedTimeZones(), saved), [saved]);
  const [browser] = useState(browserTimeZone);
  const [search, setSearch] = useState("");
  const matches = useMemo(() => filterTimeZones(zones, search), [zones, search]);

  const save = async () => {
    setError(null);
    setFormError(null);
    try {
      const me = await update.mutateAsync({ timezone: value });
      setValue(me.timezone);
      toast.success("Time zone saved");
    } catch (err) {
      const field = err instanceof ApiError ? meFieldError(err.fields, "timezone") : undefined;
      if (field) {
        setError(field);
        triggerRef.current?.focus();
      } else setFormError(errorMessage(err));
    }
  };

  return (
    <Section title="Time zone">
      <div className="flex flex-col gap-2">
        <span id="timezone-label" className="text-sm font-medium">
          Time zone
        </span>
        <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
          <Popover
            open={open}
            onOpenChange={(next) => {
              setOpen(next);
              if (next) setSearch("");
            }}
          >
            <PopoverTrigger asChild>
              <Button
                ref={triggerRef}
                type="button"
                variant="outline"
                role="combobox"
                aria-expanded={open}
                aria-haspopup="listbox"
                aria-labelledby="timezone-label timezone-value"
                aria-invalid={error ? true : undefined}
                aria-describedby={error ? "timezone-error" : undefined}
                className="w-full justify-between sm:w-72"
              >
                <span id="timezone-value" className="truncate">
                  {value}
                </span>
                <ChevronsUpDown aria-hidden="true" className="opacity-60" />
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-[min(18rem,calc(100vw-2rem))] p-0" align="start">
              {/* own filtering: with no match the list shows one disabled option instead of being
                  an empty listbox (axe aria-required-children) */}
              <Command shouldFilter={false}>
                <CommandInput
                  placeholder="Search time zones"
                  aria-label="Search time zones"
                  value={search}
                  onValueChange={setSearch}
                  className="h-11 lg:h-10"
                />
                <CommandList>
                  {matches.length === 0 ? (
                    <CommandItem disabled value="no-match" className="min-h-11 lg:min-h-8">
                      No time zone matches.
                    </CommandItem>
                  ) : null}
                  {matches.map((zone) => (
                    <CommandItem
                      key={zone}
                      value={zone}
                      className="min-h-11 lg:min-h-8"
                      onSelect={() => {
                        setValue(zone);
                        setError(null);
                        setOpen(false);
                      }}
                    >
                      <Check
                        aria-hidden="true"
                        className={zone === value ? "opacity-100" : "opacity-0"}
                      />
                      {zone}
                    </CommandItem>
                  ))}
                </CommandList>
              </Command>
            </PopoverContent>
          </Popover>
          {browser && browser !== value ? (
            <Button
              type="button"
              variant="link"
              className="h-auto min-h-11 justify-start px-0 whitespace-normal lg:min-h-9"
              onClick={() => setValue(browser)}
            >
              Use this browser&apos;s time zone ({browser})
            </Button>
          ) : null}
        </div>
        {error ? (
          <p id="timezone-error" className="text-sm text-conflict-error">
            {error}
          </p>
        ) : null}
      </div>
      <InlineAlert message={formError} />
      <div className={saveRowClass}>
        <Button type="button" className={saveButtonClass} onClick={() => void save()}>
          {update.isPending ? "Saving…" : "Save time zone"}
        </Button>
      </div>
    </Section>
  );
}
