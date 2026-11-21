import "server-only";
import { makeApi } from "./api";

export type HealthView = { ok: boolean; label: string; version: string | null };

/** Status line on the placeholder home page; proves the web → generated client → API path works. */
export async function getApiHealth(): Promise<HealthView> {
  try {
    const { data } = await makeApi().GET("/api/v1/health/", {
      cache: "no-store",
    });
    if (!data) return { ok: false, label: "error", version: null };
    return {
      ok: data.status === "ok",
      label: data.status,
      version: data.version,
    };
  } catch {
    return { ok: false, label: "unreachable", version: null };
  }
}
