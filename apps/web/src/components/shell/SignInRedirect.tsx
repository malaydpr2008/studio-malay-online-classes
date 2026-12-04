"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { currentPath, loginPath } from "@/lib/redirects";

/** Not signed in: replace the page with /auth/login?next=<this page>. */
export function SignInRedirect() {
  const router = useRouter();
  useEffect(() => {
    router.replace(loginPath(currentPath(window.location)));
  }, [router]);
  return (
    <main id="main" tabIndex={-1} className="p-6">
      <p role="status" className="text-muted">
        Redirecting to sign in…
      </p>
    </main>
  );
}
