"use client";

import { useSyncExternalStore } from "react";
import { api } from "@/lib/api";
import { THEMES, type Theme } from "@/styles/tokens";

export const THEME_STORAGE_KEY = "studio-theme";
const LABELS: Record<Theme, string> = {
  light: "Light",
  sepia: "Sepia",
  dark: "Dark",
};

// The theme lives on <html data-theme> (set before first paint by the script in layout.tsx);
// this component only reads and changes that attribute.
function subscribe(onChange: () => void): () => void {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });
  return () => observer.disconnect();
}

function currentTheme(): Theme {
  const value = document.documentElement.getAttribute("data-theme");
  return THEMES.includes(value as Theme) ? (value as Theme) : "light";
}

/** Set the theme on <html> and remember it (reused by /me and the session sync, contracts/ui.md §0). */
export function applyTheme(next: Theme): void {
  document.documentElement.setAttribute("data-theme", next);
  try {
    localStorage.setItem(THEME_STORAGE_KEY, next);
  } catch {
    // private mode: the choice lasts for this page only
  }
}

/** The theme currently on <html data-theme>; `null` while rendering on the server. */
export function useDocumentTheme(): Theme | null {
  return useSyncExternalStore(subscribe, currentTheme, () => null);
}

/**
 * Saves the choice to the profile when someone is signed in (research R9); signed out the API
 * answers 401/403 and nothing else happens. Never blocks or reverts the local choice.
 */
function saveToProfile(theme: Theme): void {
  void api()
    .PATCH("/api/v1/me/", { body: { preferred_theme: theme } })
    .catch(() => undefined);
}

/** Display preference only (kept in localStorage; never used for anything security-related). */
export function ThemeSwitcher() {
  const theme = useDocumentTheme();

  return (
    <fieldset className="flex gap-2">
      <legend className="sr-only">Theme</legend>
      {THEMES.map((name) => (
        <button
          key={name}
          type="button"
          aria-pressed={theme === name}
          onClick={() => {
            applyTheme(name);
            saveToProfile(name);
          }}
          className="min-h-11 rounded border border-subtle bg-panel px-3 text-sm text-primary aria-pressed:font-semibold aria-pressed:text-accent"
        >
          {LABELS[name]}
        </button>
      ))}
    </fieldset>
  );
}
