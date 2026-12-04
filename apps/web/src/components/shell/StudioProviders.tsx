"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { makeQueryClient } from "@/lib/query";

/** One QueryClient per browser tab, wired to the global 401 / `mfa_setup_required` handler. */
export function StudioProviders({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [client] = useState(() => makeQueryClient((url) => router.replace(url)));
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
