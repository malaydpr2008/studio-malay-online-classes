"use client";

import { useEffect } from "react";
import { currentPath, loginPath } from "@/lib/redirects";

/** Not signed in: replace the page with /auth/login?next=<this page>. */
export function SignInRedirect() {
  // a full navigation: this page has no app state to keep, and it works before the router is ready
  useEffect(() => {
    window.location.replace(loginPath(currentPath(window.location)));
  }, []);
  return (
    <main id="main" tabIndex={-1} className="p-6">
      <p role="status" className="text-muted">
        Redirecting to sign in…
      </p>
    </main>
  );
}
