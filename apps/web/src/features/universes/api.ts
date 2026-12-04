import type { components } from "@studio/api-client";
import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
  type InfiniteData,
} from "@tanstack/react-query";
import { api, unwrap } from "@/lib/api";

export type Project = components["schemas"]["Project"];
export type ProjectListItem = components["schemas"]["ProjectListItem"];
export type ProjectPage = components["schemas"]["PaginatedProjectListItemList"];
export type UniverseView = "active" | "archived" | "trash";

export const UNIVERSE_VIEWS: readonly UniverseView[] = ["active", "archived", "trash"];

export function parseView(value: string | null): UniverseView {
  return UNIVERSE_VIEWS.includes(value as UniverseView) ? (value as UniverseView) : "active";
}

/** Query keys (playbook §3): one universe's keys start with ["project", id]. */
export const universeKeys = {
  lists: () => ["projects"] as const,
  list: (view: UniverseView, q: string) => ["projects", view, q] as const,
  bySlug: (slug: string) => ["project-by-slug", slug] as const,
  detail: (id: string) => ["project", id] as const,
};

function listQuery(view: UniverseView, q: string, cursor?: string) {
  const query: {
    archived?: boolean;
    trashed?: boolean;
    q?: string;
    cursor?: string;
    limit: number;
  } = { limit: 50 };
  if (view === "trash") query.trashed = true;
  else query.archived = view === "archived";
  if (q) query.q = q;
  if (cursor) query.cursor = cursor;
  return query;
}

/** GET /projects/ with Load more (contracts/ui.md §4). */
export function useUniverses(view: UniverseView, q: string) {
  return useInfiniteQuery({
    queryKey: universeKeys.list(view, q),
    initialPageParam: undefined as string | undefined,
    queryFn: ({ pageParam }) =>
      unwrap(api().GET("/api/v1/projects/", { params: { query: listQuery(view, q, pageParam) } })),
    getNextPageParam: (page: ProjectPage) => page.next ?? undefined,
  });
}

/** The switcher's list: first page of active universes, last edited first (contracts/ui.md §6). */
export function useSwitcherUniverses() {
  return useQuery({
    queryKey: [...universeKeys.list("active", ""), "switcher"] as const,
    queryFn: () =>
      unwrap(
        api().GET("/api/v1/projects/", {
          params: { query: { archived: false, ordering: "-updated_at", limit: 50 } },
        }),
      ),
  });
}

/** GET /projects/by-slug/{slug}/ (404 for missing, trashed or not a member). */
export function useUniverseBySlug(slug: string) {
  const queryClient = useQueryClient();
  return useQuery({
    queryKey: universeKeys.bySlug(slug),
    queryFn: async () => {
      const project = await unwrap(
        api().GET("/api/v1/projects/by-slug/{slug}/", { params: { path: { slug } } }),
      );
      queryClient.setQueryData(universeKeys.detail(project.id), project);
      return project;
    },
  });
}

export type CreateUniverseInput = { id: string; title: string };

/** POST /projects/ with a client `id` (idempotent on retry, research R15). */
export function useCreateUniverse() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: CreateUniverseInput) =>
      unwrap(api().POST("/api/v1/projects/", { body: { id: input.id, title: input.title } })),
    onSuccess: (project) => {
      queryClient.setQueryData(universeKeys.detail(project.id), project);
      queryClient.setQueryData(universeKeys.bySlug(project.slug), project);
      // show it at once at the top of the unfiltered Active list, then refresh every list
      queryClient.setQueryData<InfiniteData<ProjectPage, string | undefined>>(
        universeKeys.list("active", ""),
        (data) => {
          if (!data || data.pages.length === 0) return data;
          const [first, ...rest] = data.pages;
          if (!first || first.results.some((p) => p.id === project.id)) return data;
          return { ...data, pages: [{ ...first, results: [project, ...first.results] }, ...rest] };
        },
      );
      void queryClient.invalidateQueries({ queryKey: universeKeys.lists() });
    },
  });
}
