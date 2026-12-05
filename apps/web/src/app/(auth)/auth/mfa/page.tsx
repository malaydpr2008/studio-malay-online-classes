import type { Metadata } from "next";
import { Suspense } from "react";
import { MfaFlow } from "@/features/auth";

export const metadata: Metadata = { title: "Two-step sign-in · Story Studio" };

export default function MfaPage() {
  return (
    <Suspense>
      <MfaFlow />
    </Suspense>
  );
}
