"use client";

import {
  Info,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
} from "lucide-react";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { ReadOnlyNotice } from "@/components/ui/ReadOnlyNotice";
import { useUniverseLifecycle } from "@/features/universes/components/UniverseActions";
import { cn } from "@/lib/utils";
import { BinderNav } from "./Binder";
import { InspectorDetails } from "./Inspector";
import { MeMenu } from "./MeMenu";
import { useUniverse } from "./UniverseContext";
import { UniverseSwitcher } from "./UniverseSwitcher";
import { usePanes } from "./usePanes";

const drawerClass =
  "top-0 h-dvh max-h-dvh w-[85vw] max-w-xs translate-y-0 rounded-none border-y-0 sm:max-w-xs data-[state=closed]:zoom-out-100 data-[state=open]:zoom-in-100";

/**
 * Three-pane universe shell (contracts/ui.md §6; docs/07 §3): TopBar, Binder (240 px), main,
 * Inspector (280 px, hidden on settings routes). Below 1024 px the panes open as side drawers
 * (dialogs: Escape or Close returns focus to the button that opened them).
 */
export function StudioShell({ children }: { children: ReactNode }) {
  const { project, archived, isOwner } = useUniverse();
  const pathname = usePathname();
  const onSettings = pathname.includes("/settings");
  const [panes, setPane] = usePanes();
  const [drawer, setDrawer] = useState<"binder" | "details" | null>(null);

  const notice = archived
    ? "This universe is archived. Unarchive it to make changes."
    : project.my_role === "reader"
      ? "You can read this universe but not change it."
      : null;

  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex min-h-14 items-center gap-2 border-b border-subtle bg-paper px-2 lg:px-4">
        <Dialog
          open={drawer === "binder"}
          onOpenChange={(open) => setDrawer(open ? "binder" : null)}
        >
          <DialogTrigger asChild>
            <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open binder">
              <Menu aria-hidden="true" />
            </Button>
          </DialogTrigger>
          <DialogContent className={cn(drawerClass, "left-0 translate-x-0")}>
            <DialogTitle>Binder</DialogTitle>
            <DialogDescription className="sr-only">Pages of this universe.</DialogDescription>
            <BinderNav slug={project.slug} onNavigate={() => setDrawer(null)} />
          </DialogContent>
        </Dialog>
        <UniverseSwitcher />
        <div className="ml-auto flex items-center gap-1">
          {onSettings ? null : (
            <Dialog
              open={drawer === "details"}
              onOpenChange={(open) => setDrawer(open ? "details" : null)}
            >
              <DialogTrigger asChild>
                <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open details">
                  <Info aria-hidden="true" />
                </Button>
              </DialogTrigger>
              <DialogContent className={cn(drawerClass, "right-0 left-auto translate-x-0")}>
                <DialogTitle>Details</DialogTitle>
                <DialogDescription className="sr-only">About this universe.</DialogDescription>
                <InspectorDetails heading={false} />
              </DialogContent>
            </Dialog>
          )}
          <MeMenu />
        </div>
      </header>
      {notice ? (
        <ReadOnlyNotice
          message={notice}
          action={archived && isOwner ? <UnarchiveAction /> : undefined}
        />
      ) : null}

      <div className="flex flex-1">
        <aside
          aria-label="Binder"
          className={cn(
            "hidden shrink-0 flex-col gap-2 border-r border-subtle bg-paper p-2 lg:flex",
            panes.binder ? "w-60" : "w-14",
          )}
        >
          <div
            className={cn("flex items-center", panes.binder ? "justify-between" : "justify-center")}
          >
            {panes.binder ? <span className="px-3 text-sm font-semibold">Binder</span> : null}
            <Button
              variant="ghost"
              size="icon"
              aria-label={panes.binder ? "Hide binder" : "Show binder"}
              aria-expanded={panes.binder}
              aria-controls="binder-content"
              onClick={() => setPane("binder", !panes.binder)}
            >
              {panes.binder ? (
                <PanelLeftClose aria-hidden="true" />
              ) : (
                <PanelLeftOpen aria-hidden="true" />
              )}
            </Button>
          </div>
          <div id="binder-content" hidden={!panes.binder}>
            <BinderNav slug={project.slug} />
          </div>
        </aside>

        <main id="main" tabIndex={-1} className="min-w-0 flex-1 px-4 py-6 lg:px-8">
          {children}
        </main>

        {onSettings ? null : (
          <aside
            aria-label="Inspector"
            className={cn(
              "hidden shrink-0 flex-col gap-2 border-l border-subtle bg-paper p-2 lg:flex",
              panes.inspector ? "w-70" : "w-14",
            )}
          >
            <div className={cn("flex", panes.inspector ? "justify-end" : "justify-center")}>
              <Button
                variant="ghost"
                size="icon"
                aria-label={panes.inspector ? "Hide inspector" : "Show inspector"}
                aria-expanded={panes.inspector}
                aria-controls="inspector-content"
                onClick={() => setPane("inspector", !panes.inspector)}
              >
                {panes.inspector ? (
                  <PanelRightClose aria-hidden="true" />
                ) : (
                  <PanelRightOpen aria-hidden="true" />
                )}
              </Button>
            </div>
            <div id="inspector-content" hidden={!panes.inspector} className="px-2">
              <InspectorDetails headingId="inspector-heading" />
            </div>
          </aside>
        )}
      </div>
    </div>
  );
}

/** "Unarchive" in the archived notice (owner): toast, notice gone, focus the page's h1. */
function UnarchiveAction() {
  const { project } = useUniverse();
  const [error, setError] = useState<string | null>(null);
  const lifecycle = useUniverseLifecycle(setError);
  const run = async () => {
    setError(null);
    const failed = await lifecycle.unarchive(project);
    if (failed) {
      setError(failed);
      return;
    }
    setTimeout(() => {
      const h1 = document.querySelector<HTMLElement>("#main h1");
      if (!h1) return;
      h1.tabIndex = -1;
      h1.focus();
    }, 0);
  };
  return (
    <>
      <Button
        variant="outline"
        size="sm"
        className="min-h-11 lg:min-h-8"
        disabled={lifecycle.pending}
        onClick={() => void run()}
      >
        Unarchive
      </Button>
      {error ? (
        <p role="alert" className="text-conflict-error">
          {error}
        </p>
      ) : null}
    </>
  );
}
