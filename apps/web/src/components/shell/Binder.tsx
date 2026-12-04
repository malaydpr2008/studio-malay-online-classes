"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Separator } from "@/components/ui/separator";
import { cn } from "@/lib/utils";

const linkClass =
  "flex min-h-11 items-center rounded px-3 text-sm text-primary hover:bg-panel aria-[current=page]:bg-panel aria-[current=page]:font-semibold lg:min-h-9";

/** Binder navigation (contracts/ui.md §6): Overview, then Settings and Trash. */
export function BinderNav({ slug, onNavigate }: { slug: string; onNavigate?: () => void }) {
  const pathname = usePathname();
  const base = `/projects/${slug}`;
  const links = [
    { href: base, label: "Overview" },
    null,
    { href: `${base}/settings/general`, label: "Settings" },
    { href: `${base}/settings/trash`, label: "Trash" },
  ];
  return (
    <nav aria-label="Universe">
      <ul className="flex flex-col gap-1">
        {links.map((link, i) =>
          link === null ? (
            <li key={`sep-${i}`} aria-hidden="true" className="py-1">
              <Separator />
            </li>
          ) : (
            <li key={link.href}>
              <Link
                href={link.href}
                aria-current={pathname === link.href ? "page" : undefined}
                className={cn(linkClass)}
                onClick={onNavigate}
              >
                {link.label}
              </Link>
            </li>
          ),
        )}
      </ul>
    </nav>
  );
}
