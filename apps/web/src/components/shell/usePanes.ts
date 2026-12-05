"use client";

import { useCallback, useSyncExternalStore } from "react";

/** Open/closed state of the binder and inspector, kept in localStorage["studio-panes"]. */
export type Panes = { binder: boolean; inspector: boolean };

export const PANES_KEY = "studio-panes";
const DEFAULT: Panes = { binder: true, inspector: true };
const listeners = new Set<() => void>();
let cache: { raw: string | null; value: Panes } = { raw: null, value: DEFAULT };

export function parsePanes(raw: string | null): Panes {
  if (!raw) return DEFAULT;
  try {
    const data = JSON.parse(raw) as Partial<Panes>;
    return {
      binder: typeof data.binder === "boolean" ? data.binder : true,
      inspector: typeof data.inspector === "boolean" ? data.inspector : true,
    };
  } catch {
    return DEFAULT;
  }
}

function read(): Panes {
  let raw: string | null = null;
  try {
    raw = localStorage.getItem(PANES_KEY);
  } catch {
    raw = null;
  }
  if (raw !== cache.raw) cache = { raw, value: parsePanes(raw) };
  return cache.value;
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  window.addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
}

export function usePanes(): [Panes, (pane: keyof Panes, open: boolean) => void] {
  const panes = useSyncExternalStore(subscribe, read, () => DEFAULT);
  const setPane = useCallback((pane: keyof Panes, open: boolean) => {
    const next = { ...read(), [pane]: open };
    try {
      localStorage.setItem(PANES_KEY, JSON.stringify(next));
    } catch {
      // private mode: this page only
      cache = { raw: JSON.stringify(next), value: next };
    }
    listeners.forEach((l) => l());
  }, []);
  return [panes, setPane];
}
