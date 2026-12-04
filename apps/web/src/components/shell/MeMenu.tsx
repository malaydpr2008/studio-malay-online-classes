"use client";

import { useQueryClient } from "@tanstack/react-query";
import { ChevronDown, UserRound } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { signOut } from "@/lib/auth";
import { useSession } from "./SessionGate";

/** Account menu (contracts/ui.md §4 AppHeader): Profile, Sign out. */
export function MeMenu() {
  const me = useSession();
  const router = useRouter();
  const queryClient = useQueryClient();
  const name = me.display_name || me.email;

  const onSignOut = async () => {
    await signOut();
    queryClient.clear();
    router.replace("/auth/login");
  };

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        {/* the name shown is part of the accessible name (WCAG 2.5.3 label in name) */}
        <Button variant="ghost" aria-label={`${name}, account menu`} className="max-w-[60vw]">
          {/* below 640 px only the icon shows (the header is narrow); the name stays in the label */}
          <UserRound aria-hidden="true" className="sm:hidden" />
          <span className="hidden max-w-48 truncate sm:inline">{name}</span>
          <ChevronDown aria-hidden="true" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuItem asChild className="min-h-11 lg:min-h-9">
          <Link href="/me">Profile</Link>
        </DropdownMenuItem>
        <DropdownMenuItem className="min-h-11 lg:min-h-9" onSelect={() => void onSignOut()}>
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
