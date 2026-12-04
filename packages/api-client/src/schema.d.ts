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
        patch?: never;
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
