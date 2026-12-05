import { headers } from "next/headers";
import type { ReactNode } from "react";
import { SessionGate } from "@/components/shell/SessionGate";
import { SignInRedirect } from "@/components/shell/SignInRedirect";
import { StudioProviders } from "@/components/shell/StudioProviders";
import { apiBaseUrl } from "@/lib/api";

/** allauth session check on the server (research R17). `null` = could not ask (client gate decides). */
async function hasSession(cookie: string): Promise<boolean | null> {
  try {
    const response = await fetch(`${apiBaseUrl()}/_allauth/browser/v1/auth/session`, {
      headers: { cookie, accept: "application/json" },
      cache: "no-store",
    });
    if (response.status === 200) return true;
    if (response.status === 401 || response.status === 410) return false;
    return null;
  } catch {
    return null;
  }
}

/**
 * Every studio page (contracts/ui.md §0 Session gate): no session → sign in (with `next`, set by
 * the client because a layout does not know the URL); otherwise the client SessionGate loads /me/.
 */
export default async function StudioLayout({ children }: { children: ReactNode }) {
  const cookie = (await headers()).get("cookie") ?? "";
  const session = cookie.includes("sessionid=") ? await hasSession(cookie) : false;
  if (session === false) return <SignInRedirect />;
  return (
    <StudioProviders>
      <SessionGate>{children}</SessionGate>
    </StudioProviders>
  );
}
