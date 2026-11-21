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
        Health: {
            checks: components["schemas"]["HealthChecks"];
            status: components["schemas"]["CheckStatusEnum"];
            version: string;
        };
        HealthChecks: {
            database: components["schemas"]["CheckStatusEnum"];
            redis: components["schemas"]["CheckStatusEnum"];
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
}
