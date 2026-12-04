import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";
import { ApiError } from "./errors";
import { onApiError } from "./api";

/**
 * The studio's QueryClient (playbook §3). Every failed query or mutation goes through the one
 * global handler (401 → sign in, 403 `mfa_setup_required` → setup; contracts/ui.md §0).
 * Client errors (4xx) are never retried; network and server errors are retried once.
 */
export function makeQueryClient(navigate: (url: string) => void): QueryClient {
  const onError = (error: unknown) => {
    onApiError(error, navigate);
  };
  return new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        refetchOnWindowFocus: false,
        retry: (failureCount, error) => shouldRetry(failureCount, error),
      },
      mutations: { retry: false },
    },
  });
}

export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (error instanceof ApiError && error.status >= 400 && error.status < 500) return false;
  return failureCount < 1;
}
