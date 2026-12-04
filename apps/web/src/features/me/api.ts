import type { Me } from "@studio/api-client";
import { useQuery } from "@tanstack/react-query";
import { api, unwrap } from "@/lib/api";

export const meKeys = {
  me: () => ["me"] as const,
};

/** GET /api/v1/me/ (contracts/api.md §3): who is signed in; exempt from the two-step requirement. */
export function useMeQuery() {
  return useQuery<Me>({
    queryKey: meKeys.me(),
    queryFn: () => unwrap(api().GET("/api/v1/me/")),
  });
}
