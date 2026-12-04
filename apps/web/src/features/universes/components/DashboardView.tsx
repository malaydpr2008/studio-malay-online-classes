"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorState } from "@/components/ui/ErrorState";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { parseView, UNIVERSE_VIEWS, useUniverses, type UniverseView } from "../api";
import { NewUniverseDialog } from "./NewUniverseDialog";
import { TrashCard, UniverseCard } from "./UniverseCard";

const SEARCH_DEBOUNCE_MS = 250;

/** URL for the dashboard state (`?view=active|archived|trash&q=`; defaults left out). */
export function dashboardUrl(pathname: string, view: UniverseView, q: string): string {
  const params = new URLSearchParams();
  if (view !== "active") params.set("view", view);
  if (q) params.set("q", q);
  const query = params.toString();
  return query ? `${pathname}?${query}` : pathname;
}

/** The Universes dashboard (contracts/ui.md §4). */
export function DashboardView() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const view = parseView(params.get("view"));
  const q = (params.get("q") ?? "").trim();
  const [search, setSearch] = useState(params.get("q") ?? "");
  const searchRef = useRef<HTMLInputElement>(null);

  // debounce the search box into ?q=
  useEffect(() => {
    const value = search.trim();
    if (value === q) return;
    const timer = setTimeout(
      () => router.replace(dashboardUrl(pathname, view, value), { scroll: false }),
      SEARCH_DEBOUNCE_MS,
    );
    return () => clearTimeout(timer);
  }, [search, q, view, pathname, router]);

  const clearSearch = () => {
    setSearch("");
    router.replace(dashboardUrl(pathname, view, ""), { scroll: false });
    searchRef.current?.focus();
  };

  const query = useUniverses(view, q);
  const items = query.data?.pages.flatMap((page) => page.results) ?? [];

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-serif text-3xl leading-normal">Universes</h1>
        <NewUniverseDialog />
      </div>
      <Tabs
        value={view}
        onValueChange={(next) =>
          router.replace(dashboardUrl(pathname, parseView(next), q), { scroll: false })
        }
        className="gap-6"
      >
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="w-full md:max-w-sm">
            <Label htmlFor="universe-search" className="sr-only">
              Search universes
            </Label>
            <Input
              id="universe-search"
              ref={searchRef}
              type="search"
              placeholder="Search universes"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Escape" && search) {
                  e.preventDefault();
                  clearSearch();
                }
              }}
            />
          </div>
          <TabsList aria-label="Universe list" className="w-full md:w-fit">
            <TabsTrigger value="active" className="min-h-11 min-w-20 lg:min-h-8">
              Active
            </TabsTrigger>
            <TabsTrigger value="archived" className="min-h-11 min-w-20 lg:min-h-8">
              Archived
            </TabsTrigger>
            <TabsTrigger value="trash" className="min-h-11 min-w-20 lg:min-h-8">
              Trash
            </TabsTrigger>
          </TabsList>
        </div>

        {/* one panel per tab (the tabs' aria-controls point at them); only the shown one has content */}
        {UNIVERSE_VIEWS.map((tab) => (
          <TabsContent
            key={tab}
            value={tab}
            forceMount
            className="flex flex-col gap-4 data-[state=inactive]:hidden"
          >
            {tab === view ? (
              <>
                {query.isPending ? (
                  <div
                    aria-busy="true"
                    className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
                  >
                    <span className="sr-only">Loading universes</span>
                    {Array.from({ length: 6 }, (_, i) => (
                      <Skeleton key={i} className="h-36" />
                    ))}
                  </div>
                ) : query.isError ? (
                  <ErrorState error={query.error} onRetry={() => void query.refetch()} />
                ) : items.length === 0 ? (
                  <EmptyView view={view} q={q} onClear={clearSearch} />
                ) : (
                  <>
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                      {items.map((project) =>
                        view === "trash" ? (
                          <TrashCard key={project.id} project={project} />
                        ) : (
                          <UniverseCard
                            key={project.id}
                            project={project}
                            archivedView={view === "archived"}
                          />
                        ),
                      )}
                    </div>
                    {query.hasNextPage ? (
                      <Button
                        variant="outline"
                        className="self-center"
                        onClick={() => void query.fetchNextPage()}
                      >
                        {query.isFetchingNextPage ? "Loading…" : "Load more"}
                      </Button>
                    ) : null}
                  </>
                )}
              </>
            ) : null}
          </TabsContent>
        ))}
      </Tabs>
    </div>
  );
}

function EmptyView({ view, q, onClear }: { view: UniverseView; q: string; onClear: () => void }) {
  const router = useRouter();
  const pathname = usePathname();
  if (q)
    return (
      <EmptyState
        message={`No universes match ${q}.`}
        action={
          <Button variant="outline" onClick={onClear}>
            Clear search
          </Button>
        }
      />
    );
  if (view === "archived")
    return (
      <EmptyState
        message="No archived universes."
        action={
          <Button
            variant="outline"
            onClick={() => router.replace(dashboardUrl(pathname, "active", ""))}
          >
            Show active universes
          </Button>
        }
      />
    );
  if (view === "trash")
    return <EmptyState message="Trash is empty. Trashed universes are kept for 30 days." />;
  return (
    <EmptyState message="No universes yet. Start your first one." action={<NewUniverseDialog />} />
  );
}
