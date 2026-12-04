/**
 * GENERATED from packages/api-client/schema.yml by scripts/generate.mjs — do not edit.
 * Regenerate with `just gen-client`.
 */

export interface paths {
    "/api/v1/health/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Liveness and readiness for hc-watch and the gate (home-cloud Contract "Health checks"). */
        get: operations["health_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The signed-in user
         * @description Who is signed in. Open to users who have not set up two-step yet (only `IsAuthenticated`),
         *     so the web app can see `mfa_enabled: false` and start the setup (spec FR-003; research R5).
         *     Anonymous → 401.
         */
        get: operations["me_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /**
         * Change my profile and preferences
         * @description Any of `display_name`, `timezone`, `preferred_theme`, `editor_prefs` (merged key by key). `email` and `mfa_enabled` cannot be changed here; other keys are ignored.
         */
        patch: operations["me_partial_update"];
        trace?: never;
    };
    "/api/v1/projects/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * My universes
         * @description Universes the caller is a member of; cursor-paginated. Default: active ones. `archived=true`: archived ones. `trashed=true`: universes the caller owns that are in Trash, with `purge_after`. Rows never include long text.
         */
        get: operations["projects_list"];
        put?: never;
        /**
         * Create a universe
         * @description The caller becomes its owner; the slug comes from the title. Sending the same client `id` again with the same content returns 200 with the universe; other content (or an id used elsewhere) → 409 `id_conflict`. `film` → 422 `module_not_available`.
         */
        post: operations["projects_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One universe
         * @description Members only; missing, not a member and trashed all answer the same 404.
         */
        get: operations["projects_retrieve"];
        put?: never;
        post?: never;
        /**
         * Move a universe to Trash
         * @description Owner only. Restorable for `settings.trash_days` (30) days.
         */
        delete: operations["projects_destroy"];
        options?: never;
        head?: never;
        /**
         * Edit a universe
         * @description Owner only. `revision` is required (missing → 400 `revision_required`; stale → 409 `revision_conflict` with the stored universe as `current`). Taken slug → 409 `slug_taken`; bad rich text → 422 `richtext_invalid`; archived → 409 `project_archived`. `description_text` is computed from `description_json`.
         */
        patch: operations["projects_partial_update"];
        trace?: never;
    };
    "/api/v1/projects/{project_id}/archive/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Archive a universe
         * @description Owner only. Archived universes are read-only until unarchived.
         */
        post: operations["projects_archive"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/jobs/{job_id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One background job
         * @description `/projects/{project_id}/jobs/{job_id}/…`. A job of another universe → 404.
         */
        get: operations["jobs_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/jobs/{job_id}/cancel/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Cancel a background job
         * @description Owner, editor, or the member who started the job (else 403). A finished job is returned unchanged (200).
         */
        post: operations["jobs_cancel"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/jobs/{job_id}/download/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Download a job's output file
         * @description Only while the job has succeeded, has an output file and has not expired; else 404. The file itself is sent by the web server (`X-Accel-Redirect`).
         */
        get: operations["jobs_download"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/members/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Members of a universe
         * @description Every member sees each member's name and email. Owner first.
         */
        get: operations["project_members_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/purge/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Delete a universe in Trash forever
         * @description Owner only, universe must be in Trash (else 404). `confirm_title` must equal the title exactly (after NFC; case and spaces count), else 422 `purge_confirmation_mismatch`.
         */
        post: operations["projects_purge"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/restore/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Restore a universe from Trash
         * @description Owner only (others and unknown ids → 404). Comes back as it was (archived stays archived). Restoring a universe that is not in Trash changes nothing.
         */
        post: operations["projects_restore"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/trash/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Trashed items of a universe
         * @description Array, newest first. Empty until later slices register kinds.
         */
        get: operations["trash_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/trash/purge/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Delete a trashed item forever
         * @description `/projects/{project_id}/trash/`: trashed items of the registered kinds (none in 001).
         *
         *     Every action needs `core.trash` read (readers → 403); restore then needs `d` and purge `p`
         *     on the kind's own resource.
         */
        post: operations["trash_purge"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/trash/restore/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Restore a trashed item
         * @description `/projects/{project_id}/trash/`: trashed items of the registered kinds (none in 001).
         *
         *     Every action needs `core.trash` read (readers → 403); restore then needs `d` and purge `p`
         *     on the kind's own resource.
         */
        post: operations["trash_restore"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/{project_id}/unarchive/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Unarchive a universe
         * @description Owner only.
         */
        post: operations["projects_unarchive"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/projects/by-slug/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Resolve a universe from its URL slug
         * @description Among the universes the caller is a member of, preferring one they own. Trashed universes and non-members → 404.
         */
        get: operations["projects_by_slug_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /**
         * @description * `ok` - ok
         *     * `error` - error
         * @enum {string}
         */
        CheckStatusEnum: "ok" | "error";
        /** @description The documented shape of `User.editor_prefs` (data-model.md §2, Doc issue D8). */
        EditorPrefs: {
            font: components["schemas"]["FontEnum"];
            font_size: number;
            /** Format: double */
            line_height: number;
            page_width: components["schemas"]["PageWidthEnum"];
            typewriter_scroll: boolean;
        };
        /** @description Partial `editor_prefs` for PATCH /me/ (merged into the stored dict by the service). */
        EditorPrefsPatchRequest: {
            font?: components["schemas"]["FontEnum"];
            font_size?: number;
            /** Format: double */
            line_height?: number;
            page_width?: components["schemas"]["PageWidthEnum"];
            typewriter_scroll?: boolean;
        };
        /**
         * @description * `literata` - Literata
         *     * `source_serif` - Source Serif
         *     * `noto_serif_devanagari` - Noto Serif Devanagari
         *     * `jetbrains_mono` - JetBrains Mono
         * @enum {string}
         */
        FontEnum: "literata" | "source_serif" | "noto_serif_devanagari" | "jetbrains_mono";
        Health: {
            checks: components["schemas"]["HealthChecks"];
            status: components["schemas"]["CheckStatusEnum"];
            version: string;
        };
        HealthChecks: {
            database: components["schemas"]["CheckStatusEnum"];
            redis: components["schemas"]["CheckStatusEnum"];
        };
        /**
         * @description `Job` (contracts/api.md §3): the stored fields plus `download_url`, set only while the
         *     output can be downloaded (succeeded, has a file, not expired).
         */
        Job: {
            /** Format: date-time */
            readonly created_at: string;
            readonly download_url: string | null;
            readonly error_code: string;
            readonly error_message: string;
            /** Format: date-time */
            readonly expires_at: string | null;
            /** Format: date-time */
            readonly finished_at: string | null;
            /** Format: uuid */
            readonly id: string;
            readonly job_kind: components["schemas"]["JobKindEnum"];
            readonly output_filename: string;
            readonly output_size_bytes: number | null;
            readonly params: {
                [key: string]: unknown;
            };
            readonly progress: number;
            /** Format: uuid */
            readonly project: string | null;
            /** Format: uuid */
            readonly requested_by: string | null;
            readonly result: {
                [key: string]: unknown;
            };
            /** Format: date-time */
            readonly started_at: string | null;
            readonly status: components["schemas"]["JobStatusEnum"];
        };
        /**
         * @description * `search_replace` - Search and replace
         *     * `export` - Export
         *     * `manuscript_import` - Manuscript import
         *     * `folder_export` - Folder export
         *     * `folder_import_analyze` - Folder import (analyse)
         *     * `folder_import_apply` - Folder import (apply)
         *     * `entity_merge` - Entity merge
         *     * `entity_purge_mentions` - Entity mention clean-up
         *     * `continuity_full` - Full continuity check
         *     * `label_recompute` - Time label recompute
         *     * `comic_render` - Comic render
         * @enum {string}
         */
        JobKindEnum: "search_replace" | "export" | "manuscript_import" | "folder_export" | "folder_import_analyze" | "folder_import_apply" | "entity_merge" | "entity_purge_mentions" | "continuity_full" | "label_recompute" | "comic_render";
        /**
         * @description * `queued` - Queued
         *     * `running` - Running
         *     * `succeeded` - Succeeded
         *     * `failed` - Failed
         *     * `cancelled` - Cancelled
         * @enum {string}
         */
        JobStatusEnum: "queued" | "running" | "succeeded" | "failed" | "cancelled";
        /**
         * @description The signed-in user. `mfa_enabled` is computed from allauth: false means the web app must
         *     send the user to two-step setup (spec FR-003; research R5).
         */
        Me: {
            readonly display_name: string;
            readonly editor_prefs: components["schemas"]["EditorPrefs"];
            /** Format: email */
            readonly email: string;
            /** Format: uuid */
            readonly id: string;
            readonly mfa_enabled: boolean;
            readonly preferred_theme: components["schemas"]["PreferredThemeEnum"];
            readonly timezone: string;
        };
        /**
         * @description One member of a universe. Every member sees the others' names and emails; non-members
         *     get 404 (spec FR-027a).
         */
        Member: {
            /** Format: date-time */
            readonly created_at: string;
            /** Format: uuid */
            readonly id: string;
            readonly role: components["schemas"]["ProjectRoleEnum"];
            readonly user: components["schemas"]["MemberUser"];
        };
        MemberUser: {
            readonly display_name: string;
            /** Format: email */
            readonly email: string;
            /** Format: uuid */
            readonly id: string;
        };
        /**
         * @description * `narrow` - Narrow
         *     * `medium` - Medium
         *     * `wide` - Wide
         * @enum {string}
         */
        PageWidthEnum: "narrow" | "medium" | "wide";
        PaginatedProjectListItemList: {
            next: string | null;
            previous: string | null;
            results: components["schemas"]["ProjectListItem"][];
        };
        /** @description PATCH /me/ body (schema only: the service `accounts.services.update_me` validates). */
        PatchedMeUpdateRequest: {
            display_name?: string;
            editor_prefs?: components["schemas"]["EditorPrefsPatchRequest"];
            preferred_theme?: components["schemas"]["PreferredThemeEnum"];
            timezone?: string;
        };
        /**
         * @description PATCH /projects/{project_id}/: `revision` (required; missing → 400
         *     `revision_required`) plus any of the fields below. `settings` is not writable in 001.
         */
        PatchedProjectUpdateRequest: {
            default_language?: string;
            description_json?: {
                [key: string]: unknown;
            };
            enabled_modules?: string[];
            genres?: string[];
            revision?: number;
            slug?: string;
            subtitle?: string;
            title?: string;
        };
        /**
         * @description * `light` - Light
         *     * `sepia` - Sepia
         *     * `dark` - Dark
         * @enum {string}
         */
        PreferredThemeEnum: "light" | "sepia" | "dark";
        /** @description Universe detail: the list item plus description, settings and owner. */
        Project: {
            /** Format: date-time */
            readonly archived_at: string | null;
            /** Format: date-time */
            readonly created_at: string;
            readonly default_language: string;
            /** Format: date-time */
            readonly deleted_at: string | null;
            readonly description_json: {
                [key: string]: unknown;
            };
            readonly description_text: string;
            readonly enabled_modules: components["schemas"]["ProjectModuleEnum"][];
            readonly genres: string[];
            /** Format: uuid */
            readonly id: string;
            readonly my_role: components["schemas"]["ProjectRoleEnum"];
            readonly owner: components["schemas"]["ProjectOwner"];
            /** Format: date-time */
            readonly purge_after: string | null;
            readonly revision: number;
            readonly settings: components["schemas"]["ProjectSettings"];
            readonly slug: string;
            readonly subtitle: string;
            readonly title: string;
            /** Format: date-time */
            readonly updated_at: string;
        };
        ProjectContinuitySettings: {
            readonly state_continuity_gap_minutes: number;
        };
        /**
         * @description POST /projects/. Values are normalised here with the service's own rules, so an
         *     idempotent repeat compares like with like (research R15); `create_project` checks again.
         */
        ProjectCreateRequest: {
            default_language?: string;
            enabled_modules?: string[];
            genres?: string[];
            /** Format: uuid */
            id?: string;
            subtitle?: string;
            title: string;
        };
        /** @description One universe card. `purge_after` is set only for universes in Trash (`trashed=true`). */
        ProjectListItem: {
            /** Format: date-time */
            readonly archived_at: string | null;
            /** Format: date-time */
            readonly created_at: string;
            readonly default_language: string;
            /** Format: date-time */
            readonly deleted_at: string | null;
            readonly enabled_modules: components["schemas"]["ProjectModuleEnum"][];
            readonly genres: string[];
            /** Format: uuid */
            readonly id: string;
            readonly my_role: components["schemas"]["ProjectRoleEnum"];
            /** Format: date-time */
            readonly purge_after: string | null;
            readonly revision: number;
            readonly slug: string;
            readonly subtitle: string;
            readonly title: string;
            /** Format: date-time */
            readonly updated_at: string;
        };
        /**
         * @description * `novel` - Novel
         *     * `comic` - Comic
         *     * `film` - Film
         * @enum {string}
         */
        ProjectModuleEnum: "novel" | "comic" | "film";
        ProjectOwner: {
            readonly display_name: string;
            /** Format: uuid */
            readonly id: string;
        };
        /** @description POST /projects/{project_id}/purge/: the exact title, as typed (no trimming). */
        ProjectPurgeRequest: {
            confirm_title: string;
        };
        /**
         * @description * `owner` - Owner
         *     * `editor` - Editor
         *     * `illustrator` - Illustrator
         *     * `reader` - Reader
         * @enum {string}
         */
        ProjectRoleEnum: "owner" | "editor" | "illustrator" | "reader";
        /** @description `Project.settings` (docs/domain/01-accounts-projects.md §2). Read-only in Slice 001. */
        ProjectSettings: {
            readonly continuity: components["schemas"]["ProjectContinuitySettings"];
            readonly trash_days: number;
            readonly word_count_mode: string;
        };
        /** @description `TrashAction` body of `trash/restore/` and `trash/purge/`. */
        TrashActionRequest: {
            /** Format: uuid */
            id: string;
            kind: string;
        };
        /** @description `TrashItem` (contracts/api.md §3). */
        TrashItem: {
            /** Format: date-time */
            readonly deleted_at: string | null;
            /** Format: uuid */
            readonly id: string;
            readonly kind: string;
            readonly title: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    health_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Health"];
                };
            };
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Health"];
                };
            };
        };
    };
    me_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Me"];
                };
            };
        };
    };
    me_partial_update: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedMeUpdateRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Me"];
                };
            };
        };
    };
    projects_list: {
        parameters: {
            query?: {
                /** @description true: archived universes only; false (default): active ones only. */
                archived?: boolean;
                /** @description The pagination cursor value. */
                cursor?: string;
                /** @description Number of results to return per page. */
                limit?: number;
                /** @description Sort order (default `-updated_at`). Other values are ignored. */
                ordering?: "-title" | "-updated_at" | "title" | "updated_at";
                /** @description Title contains this text (any case). */
                q?: string;
                /** @description true: the universes you own that are in Trash (ignores `archived`). */
                trashed?: boolean;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PaginatedProjectListItemList"];
                };
            };
        };
    };
    projects_create: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProjectCreateRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Project"];
                };
            };
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Project"];
                };
            };
        };
    };
    projects_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Project"];
                };
            };
        };
    };
    projects_destroy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description No response body */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    projects_partial_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedProjectUpdateRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Project"];
                };
            };
        };
    };
    projects_archive: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Project"];
                };
            };
        };
    };
    jobs_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Job"];
                };
            };
        };
    };
    jobs_cancel: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Job"];
                };
            };
        };
    };
    jobs_download: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The output file. */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/octet-stream": string;
                };
            };
        };
    };
    project_members_list: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Member"][];
                };
            };
        };
    };
    projects_purge: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProjectPurgeRequest"];
            };
        };
        responses: {
            /** @description No response body */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    projects_restore: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Project"];
                };
            };
        };
    };
    trash_list: {
        parameters: {
            query?: {
                /** @description Only this kind (e.g. a key). */
                kind?: string;
            };
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TrashItem"][];
                };
            };
        };
    };
    trash_purge: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TrashActionRequest"];
            };
        };
        responses: {
            /** @description No response body */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    trash_restore: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TrashActionRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TrashItem"];
                };
            };
        };
    };
    projects_unarchive: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Project"];
                };
            };
        };
    };
    projects_by_slug_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Project"];
                };
            };
        };
    };
}
