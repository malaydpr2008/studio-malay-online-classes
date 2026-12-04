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
        /**
         * @description * `light` - Light
         *     * `sepia` - Sepia
         *     * `dark` - Dark
         * @enum {string}
         */
        PreferredThemeEnum: "light" | "sepia" | "dark";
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
}
