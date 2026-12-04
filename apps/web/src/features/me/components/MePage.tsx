"use client";

import { useSession } from "@/components/shell/SessionGate";
import { AppearanceSection } from "./AppearanceSection";
import { ConnectedAccountsSection } from "./ConnectedAccountsSection";
import { EditorSection } from "./EditorSection";
import { ProfileSection } from "./ProfileSection";
import { SecuritySection } from "./SecuritySection";
import { TimeZoneSection } from "./TimeZoneSection";

/** `/me` (contracts/ui.md §5): one column of sections, each saving only its own fields. */
export function MePage() {
  const me = useSession();
  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-serif text-3xl leading-normal">Your profile</h1>
      <p className="text-sm break-all text-muted">Signed in as {me.email}</p>
      <ProfileSection me={me} />
      <AppearanceSection saved={me.preferred_theme} />
      <TimeZoneSection saved={me.timezone} />
      <EditorSection saved={me.editor_prefs} />
      <SecuritySection />
      <ConnectedAccountsSection />
    </div>
  );
}
