"use client";

import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/components/ui/ErrorState";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupCard } from "@/components/ui/radio-group";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { ApiError } from "@/lib/errors";
import { useUpdateMe, type EditorPrefs } from "../api";
import {
  checkFontSize,
  checkLineHeight,
  FONT_SIZE,
  FONTS,
  LINE_HEIGHT,
  meFieldError,
  PAGE_WIDTHS,
  type FontValue,
  type PageWidthValue,
} from "../lib/prefs";
import { InlineAlert, PreviewLines, saveButtonClass, saveRowClass, Section } from "./Section";

type Errors = Partial<Record<"font" | "font_size" | "line_height" | "page_width", string>>;

/** Writing-editor preferences (`editor_prefs`, docs/domain/01 §1) with a live preview. */
export function EditorSection({ saved }: { saved: EditorPrefs }) {
  const update = useUpdateMe();
  const [font, setFont] = useState<FontValue>(saved.font);
  const [fontSize, setFontSize] = useState(String(saved.font_size));
  const [lineHeight, setLineHeight] = useState(String(saved.line_height));
  const [pageWidth, setPageWidth] = useState<PageWidthValue>(saved.page_width);
  const [typewriter, setTypewriter] = useState(saved.typewriter_scroll);
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string | null>(null);

  const size = checkFontSize(fontSize);
  const spacing = checkLineHeight(lineHeight);
  const previewSize = "value" in size ? size.value : saved.font_size;
  const previewSpacing = "value" in spacing ? spacing.value : saved.line_height;
  const stack = FONTS.find((f) => f.value === font)?.stack;
  const width = PAGE_WIDTHS.find((w) => w.value === pageWidth)?.maxWidth;

  const focus = (id: string) => document.getElementById(id)?.focus();

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    const next: Errors = {};
    if ("error" in size) next.font_size = size.error;
    if ("error" in spacing) next.line_height = spacing.error;
    setErrors(next);
    if (next.font_size) return focus("editor-font-size");
    if (next.line_height) return focus("editor-line-height");
    if (!("value" in size) || !("value" in spacing)) return;
    try {
      const me = await update.mutateAsync({
        editor_prefs: {
          font,
          font_size: size.value,
          line_height: spacing.value,
          page_width: pageWidth,
          typewriter_scroll: typewriter,
        },
      });
      setFontSize(String(me.editor_prefs.font_size));
      setLineHeight(String(me.editor_prefs.line_height));
      toast.success("Editor saved");
    } catch (err) {
      if (err instanceof ApiError) {
        const server: Errors = {};
        for (const key of ["font", "font_size", "line_height", "page_width"] as const) {
          const message = meFieldError(err.fields, `editor_prefs.${key}`);
          if (message && err.fields[`editor_prefs.${key}`]) server[key] = message;
        }
        if (Object.keys(server).length > 0) {
          setErrors(server);
          const first = (["font", "font_size", "line_height", "page_width"] as const).find(
            (k) => server[k],
          );
          if (first) focus(`editor-${first.replace("_", "-")}`);
          return;
        }
        const whole = meFieldError(err.fields, "editor_prefs");
        if (whole) return setFormError(whole);
      }
      setFormError(errorMessage(err));
    }
  };

  const errorLine = (key: keyof Errors) =>
    errors[key] ? (
      <p id={`editor-${key}-error`} className="text-sm text-conflict-error">
        {errors[key]}
      </p>
    ) : null;
  const described = (key: keyof Errors) =>
    errors[key] ? { "aria-invalid": true as const, "aria-describedby": `editor-${key}-error` } : {};

  return (
    <Section title="Editor">
      <form method="post" noValidate onSubmit={(e) => void save(e)} className="flex flex-col gap-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="flex flex-col gap-2">
            <Label htmlFor="editor-font">Font</Label>
            <Select value={font} onValueChange={(v) => setFont(v as FontValue)}>
              <SelectTrigger id="editor-font" className="w-full" {...described("font")}>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {FONTS.map((f) => (
                  <SelectItem key={f.value} value={f.value} className="min-h-11 lg:min-h-9">
                    {f.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {errorLine("font")}
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="editor-font-size">Font size (px)</Label>
            <Input
              id="editor-font-size"
              type="number"
              inputMode="numeric"
              min={FONT_SIZE.min}
              max={FONT_SIZE.max}
              step={FONT_SIZE.step}
              value={fontSize}
              onChange={(e) => setFontSize(e.target.value)}
              {...described("font_size")}
            />
            {errorLine("font_size")}
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="editor-line-height">Line spacing</Label>
            <Input
              id="editor-line-height"
              type="number"
              inputMode="decimal"
              min={LINE_HEIGHT.min}
              max={LINE_HEIGHT.max}
              step={LINE_HEIGHT.step}
              value={lineHeight}
              onChange={(e) => setLineHeight(e.target.value)}
              {...described("line_height")}
            />
            {errorLine("line_height")}
          </div>
        </div>
        <div className="flex flex-col gap-2">
          <span className="text-sm font-medium" aria-hidden="true">
            Page width
          </span>
          <RadioGroup
            aria-label="Page width"
            value={pageWidth}
            onValueChange={(v) => setPageWidth(v as PageWidthValue)}
            className="flex flex-wrap gap-2"
          >
            {PAGE_WIDTHS.map((w) => (
              <RadioGroupCard key={w.value} value={w.value}>
                {w.label}
              </RadioGroupCard>
            ))}
          </RadioGroup>
          {errorLine("page_width")}
        </div>
        <div className="flex flex-col gap-1">
          <div className="flex items-center gap-3">
            <Switch
              id="editor-typewriter"
              checked={typewriter}
              onCheckedChange={setTypewriter}
              aria-describedby="editor-typewriter-help"
              // 44-px touch target around the small track (padding outside the painted area)
              className="box-content bg-clip-content p-[13px]"
            />
            <Label htmlFor="editor-typewriter">Typewriter scrolling</Label>
          </div>
          <p id="editor-typewriter-help" className="text-sm text-muted">
            Keeps the line you are typing in the middle of the screen.
          </p>
        </div>
        <figure
          aria-label="Editor preview"
          className="overflow-hidden rounded border border-subtle bg-canvas p-3"
        >
          <div
            className="mx-auto flex flex-col gap-1 bg-paper p-3"
            style={{
              fontFamily: stack,
              fontSize: `${previewSize}px`,
              lineHeight: previewSpacing,
              maxWidth: width,
            }}
          >
            <PreviewLines />
          </div>
        </figure>
        <InlineAlert message={formError} />
        <div className={saveRowClass}>
          <Button type="submit" className={saveButtonClass}>
            {update.isPending ? "Saving…" : "Save editor settings"}
          </Button>
        </div>
      </form>
    </Section>
  );
}
