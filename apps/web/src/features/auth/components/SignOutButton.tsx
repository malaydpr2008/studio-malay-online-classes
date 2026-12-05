"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { signOut } from "@/lib/auth";

/** The only exit from /auth/mfa (contracts/ui.md §2): ends the session → /auth/login. */
export function SignOutButton() {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  return (
    <Button
      type="button"
      variant="link"
      className="self-start px-0"
      onClick={async () => {
        setPending(true);
        await signOut();
        router.replace("/auth/login");
      }}
    >
      {pending ? "Signing out…" : "Sign out"}
    </Button>
  );
}
