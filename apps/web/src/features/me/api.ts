import type { components, Me } from "@studio/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "@/lib/api";
import { getProviderAccounts, getRecoveryCodeCount } from "@/lib/auth";

export type MeUpdate = components["schemas"]["PatchedMeUpdateRequest"];
export type EditorPrefs = components["schemas"]["EditorPrefs"];

export const meKeys = {
  me: () => ["me"] as const,
  recoveryCount: () => ["me", "recovery-codes"] as const,
  providers: () => ["me", "providers"] as const,
};

/** GET /api/v1/me/ (contracts/api.md §3): who is signed in; exempt from the two-step requirement. */
export function useMeQuery() {
  return useQuery<Me>({
    queryKey: meKeys.me(),
    queryFn: () => unwrap(api().GET("/api/v1/me/")),
  });
}

/** PATCH /api/v1/me/ with one section's fields (last write wins; editor_prefs merge per key). */
export function useUpdateMe() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: MeUpdate) => unwrap(api().PATCH("/api/v1/me/", { body })),
    onSuccess: (me) => queryClient.setQueryData(meKeys.me(), me),
  });
}

/** "{n} of 10 recovery codes left." (allauth authenticators list). */
export function useRecoveryCodeCount() {
  return useQuery({
    queryKey: meKeys.recoveryCount(),
    queryFn: async () => {
      const count = await getRecoveryCodeCount();
      if (!count) throw new Error("Could not load the recovery codes.");
      return count;
    },
  });
}

/** Connected social accounts (only asked for when Google sign-in is configured). */
export function useProviderAccounts(enabled: boolean) {
  return useQuery({
    queryKey: meKeys.providers(),
    enabled,
    queryFn: async () => {
      const accounts = await getProviderAccounts();
      if (!accounts) throw new Error("Could not load the connected accounts.");
      return accounts;
    },
  });
}
