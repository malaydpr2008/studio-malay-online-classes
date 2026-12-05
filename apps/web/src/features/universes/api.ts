import type { components } from "@studio/api-client";
import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
  type InfiniteData,
} from "@tanstack/react-query";
import { api, unwrap } from "@/lib/api";
import { ApiError } from "@/lib/errors";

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

// ── changes to one universe (US3/US4) ────────────────────────────────────────────────────────

export type ProjectUpdate = components["schemas"]["PatchedProjectUpdateRequest"];
export type TrashItem = components["schemas"]["TrashItem"];

/** Put a changed universe into every cache that shows it, then refresh the lists. */
export function useStoreUniverse() {
  const queryClient = useQueryClient();
  return (project: Project, oldSlug?: string) => {
    queryClient.setQueryData(universeKeys.detail(project.id), project);
    queryClient.setQueryData(universeKeys.bySlug(project.slug), project);
    if (oldSlug && oldSlug !== project.slug)
      queryClient.removeQueries({ queryKey: universeKeys.bySlug(oldSlug), exact: true });
    void queryClient.invalidateQueries({ queryKey: universeKeys.lists() });
  };
}

/** Remove one universe from a cached list page set (the card disappears at once). */
export function useDropFromLists() {
  const queryClient = useQueryClient();
  return (projectId: string) => {
    queryClient.setQueriesData<InfiniteData<ProjectPage, string | undefined>>(
      { queryKey: universeKeys.lists() },
      (data) => {
        if (!data || !Array.isArray(data.pages)) return data;
        return {
          ...data,
          pages: data.pages.map((page) => ({
            ...page,
            results: page.results.filter((p) => p.id !== projectId),
          })),
        };
      },
    );
  };
}

/** PATCH /projects/{id}/ with the loaded `revision` (always sent; 409 on a stale one). */
export function useUpdateUniverse() {
  const store = useStoreUniverse();
  return useMutation({
    mutationFn: ({
      id,
      revision,
      changes,
    }: {
      id: string;
      revision: number;
      changes: Omit<ProjectUpdate, "revision">;
      oldSlug?: string;
    }) =>
      unwrap(
        api().PATCH("/api/v1/projects/{project_id}/", {
          params: { path: { project_id: id } },
          body: { ...changes, revision },
        }),
      ),
    onSuccess: (project, variables) => store(project, variables.oldSlug),
  });
}

type Action = "archive" | "unarchive" | "restore";

async function postAction(action: Action, id: string): Promise<Project> {
  const params = { params: { path: { project_id: id } } };
  if (action === "archive")
    return unwrap(api().POST("/api/v1/projects/{project_id}/archive/", params));
  if (action === "unarchive")
    return unwrap(api().POST("/api/v1/projects/{project_id}/unarchive/", params));
  return unwrap(api().POST("/api/v1/projects/{project_id}/restore/", params));
}

/** Archive / unarchive / restore (owner only; the server decides). */
export function useUniverseAction(action: Action) {
  const store = useStoreUniverse();
  const drop = useDropFromLists();
  return useMutation({
    mutationFn: (id: string) => postAction(action, id),
    onSuccess: (project) => {
      drop(project.id);
      store(project);
    },
  });
}

/** DELETE /projects/{id}/ moves the universe to Trash (204). */
export function useTrashUniverse() {
  const queryClient = useQueryClient();
  const drop = useDropFromLists();
  return useMutation({
    mutationFn: async (project: { id: string; slug: string }) => {
      const { error, response } = await api()
        .DELETE("/api/v1/projects/{project_id}/", { params: { path: { project_id: project.id } } })
        .catch(() => ({ error: undefined, response: new Response(null, { status: 599 }) }));
      if (response.status === 599) throw new ApiError(0, {});
      if (!response.ok) throw new ApiError(response.status, error);
      return project;
    },
    onSuccess: (project) => {
      drop(project.id);
      // the open shell may still observe these: forget them without refetching (no 404 flash)
      for (const queryKey of [universeKeys.bySlug(project.slug), universeKeys.detail(project.id)]) {
        queryClient.removeQueries({ queryKey, type: "inactive" });
        void queryClient.invalidateQueries({ queryKey, refetchType: "none" });
      }
      void queryClient.invalidateQueries({ queryKey: universeKeys.lists() });
    },
  });
}

/** POST /projects/{id}/purge/ {confirm_title} (204). */
export function usePurgeUniverse() {
  const queryClient = useQueryClient();
  const drop = useDropFromLists();
  return useMutation({
    mutationFn: async ({ id, confirmTitle }: { id: string; confirmTitle: string }) => {
      const { error, response } = await api()
        .POST("/api/v1/projects/{project_id}/purge/", {
          params: { path: { project_id: id } },
          body: { confirm_title: confirmTitle },
        })
        .catch(() => ({ error: undefined, response: new Response(null, { status: 599 }) }));
      if (response.status === 599) throw new ApiError(0, {});
      if (!response.ok) throw new ApiError(response.status, error);
      return id;
    },
    onSuccess: (id) => {
      drop(id);
      void queryClient.invalidateQueries({ queryKey: universeKeys.lists() });
    },
  });
}

/** GET /projects/{id}/trash/ — a plain array (empty in Slice 001). */
export function useUniverseTrash(projectId: string) {
  return useQuery({
    queryKey: [...universeKeys.detail(projectId), "trash"] as const,
    queryFn: () =>
      unwrap(
        api().GET("/api/v1/projects/{project_id}/trash/", {
          params: { path: { project_id: projectId } },
        }),
      ),
  });
}
