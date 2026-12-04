"use client";

import { ChevronDown } from "lucide-react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useSwitcherUniverses } from "@/features/universes";
import { useUniverse } from "./UniverseContext";

/** Universe switcher (contracts/ui.md §6 TopBar). */
export function UniverseSwitcher() {
  const { project } = useUniverse();
  const router = useRouter();
  const list = useSwitcherUniverses();
  const items = list.data?.results ?? [];
  const shown = items.some((p) => p.id === project.id) ? items : [project, ...items];

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          aria-label={`Switch universe: ${project.title}`}
          title={project.title}
          className="max-w-[50vw] min-w-0 font-serif text-base lg:max-w-md"
        >
          {/* one line, cut with an ellipsis (the button is nowrap); leading-normal keeps matras */}
          <span lang={project.default_language} className="min-w-0 truncate leading-normal">
            {project.title}
          </span>
          <ChevronDown aria-hidden="true" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" className="max-w-[85vw]">
        <DropdownMenuRadioGroup
          value={project.id}
          onValueChange={(id) => {
            const target = shown.find((p) => p.id === id);
            if (target && target.id !== project.id) router.push(`/projects/${target.slug}`);
          }}
        >
          {shown.map((p) => (
            <DropdownMenuRadioItem key={p.id} value={p.id} className="min-h-11 lg:min-h-9">
              <span lang={p.default_language} className="break-words">
                {p.title}
                {p.archived_at ? " (archived)" : ""}
              </span>
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem className="min-h-11 lg:min-h-9" onSelect={() => router.push("/")}>
          All universes
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
