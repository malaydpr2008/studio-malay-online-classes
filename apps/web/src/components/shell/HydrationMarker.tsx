"use client";

import { useEffect } from "react";

/**
 * Marks <html data-hydrated> once React runs in the browser. Browser tests wait for it before
 * typing, so a form is never sent by the browser itself before its handlers are attached.
 */
export function HydrationMarker() {
  useEffect(() => {
    document.documentElement.dataset.hydrated = "true";
  }, []);
  return null;
}
