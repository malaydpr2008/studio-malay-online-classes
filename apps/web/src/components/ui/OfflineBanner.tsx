"use client";

import { useSyncExternalStore } from "react";

export const OFFLINE_MESSAGE = "You're offline. Changes can't be saved until you're back online.";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

const isOffline = () => !navigator.onLine;

/**
 * Offline banner (docs/07 §7; contracts/ui.md §0 Offline): render it as the first child of <main>.
 * The status region stays mounted (empty while online) so screen readers announce the change.
 */
export function OfflineBanner() {
  const offline = useSyncExternalStore(subscribe, isOffline, () => false);

  return (
    <div
      role="status"
      className={
        offline ? "border-b border-subtle bg-panel px-4 py-2 text-sm text-primary" : undefined
      }
    >
      {offline ? OFFLINE_MESSAGE : null}
    </div>
  );
}
