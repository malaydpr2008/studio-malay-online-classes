"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { readCookie } from "@/lib/api";
import {
  disconnectProvider,
  getConfig,
  PROVIDER_REDIRECT_URL,
  type ProviderAccount,
} from "@/lib/auth";
import { COPY } from "@/features/auth/lib/copy";
import { meKeys, useProviderAccounts } from "../api";
import { InlineAlert, Section } from "./Section";

/** Connected accounts (contracts/ui.md §5): only when Google sign-in is configured. */
export function ConnectedAccountsSection() {
  const [google, setGoogle] = useState<{ csrf: string } | null>(null);
  useEffect(() => {
    let live = true;
    // getConfig also sets the CSRF cookie the Link form posts
    void getConfig().then((config) => {
      if (live && config?.providers.some((p) => p.id === "google"))
        setGoogle({ csrf: readCookie("csrftoken") ?? "" });
    });
    return () => {
      live = false;
    };
  }, []);
  if (!google) return null;
  return <GoogleRow csrf={google.csrf} />;
}

function GoogleRow({ csrf }: { csrf: string }) {
  const queryClient = useQueryClient();
  const accounts = useProviderAccounts(true);
  const [confirm, setConfirm] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const unlinked = useRef(false);
  const linkRef = useRef<HTMLButtonElement>(null);
  // after a successful unlink the trigger is gone: focus "Link Google" once it is shown
  useEffect(() => {
    if (unlinked.current && linkRef.current) {
      unlinked.current = false;
      linkRef.current.focus();
    }
  });
  const linked = accounts.data?.find((a) => a.provider === "google");

  const unlink = async () => {
    if (!linked) return;
    setError(null);
    const result = await disconnectProvider("google", linked.uid);
    if (result.status === 200) {
      unlinked.current = true;
      // show "Not linked" + "Link Google" at once, then confirm with the server
      queryClient.setQueryData(meKeys.providers(), (old: ProviderAccount[] | undefined) =>
        (old ?? []).filter((a) => a.provider !== "google"),
      );
      setConfirm(false);
      void queryClient.invalidateQueries({ queryKey: meKeys.providers() });
      toast.success("Google unlinked");
      return;
    }
    setError(result.errors[0]?.message ?? COPY.somethingWrong);
  };

  return (
    <Section title="Connected accounts">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="font-medium">Google</p>
          {accounts.isPending ? (
            <Skeleton className="h-5 w-40" />
          ) : linked ? (
            <p className="text-sm break-all text-muted">Linked as {linked.display}</p>
          ) : (
            <p className="text-sm text-muted">Not linked</p>
          )}
        </div>
        {accounts.isPending ? null : linked ? (
          <AlertDialog open={confirm} onOpenChange={setConfirm}>
            <AlertDialogTrigger asChild>
              <Button variant="outline" className="w-full sm:w-auto">
                Unlink Google
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Unlink Google?</AlertDialogTitle>
                <AlertDialogDescription>
                  You can still sign in with your email and password.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <InlineAlert message={error} />
              <AlertDialogFooter>
                <AlertDialogCancel>Cancel</AlertDialogCancel>
                <Button variant="destructive" onClick={() => void unlink()}>
                  Unlink Google
                </Button>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        ) : (
          <form method="post" action={PROVIDER_REDIRECT_URL}>
            <input type="hidden" name="provider" value="google" />
            <input type="hidden" name="process" value="connect" />
            <input type="hidden" name="callback_url" value="/me" />
            <input type="hidden" name="csrfmiddlewaretoken" value={csrf} />
            <Button ref={linkRef} type="submit" variant="outline" className="w-full sm:w-auto">
              Link Google
            </Button>
          </form>
        )}
      </div>
    </Section>
  );
}
