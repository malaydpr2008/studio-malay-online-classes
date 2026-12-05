"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

const linkClass =
  "flex min-h-11 items-center rounded px-3 text-sm whitespace-nowrap text-primary hover:bg-panel aria-[current=page]:bg-panel aria-[current=page]:font-semibold lg:min-h-9";

/** Settings layout (contracts/ui.md §7): h1, then a vertical nav from 1024 px, a row below. */
export function SettingsFrame({ slug, children }: { slug: string; children: ReactNode }) {
  const pathname = usePathname();
  const base = `/projects/${slug}/settings`;
  const links = [
    { href: `${base}/general`, label: "General" },
    { href: `${base}/trash`, label: "Trash" },
  ];
  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-serif text-3xl leading-normal">Settings</h1>
      <div className="flex flex-col gap-6 lg:flex-row lg:gap-8">
        <nav aria-label="Settings" className="lg:w-50 lg:shrink-0">
          <ul className="flex flex-row gap-1 overflow-x-auto lg:flex-col">
            {links.map((link) => (
              <li key={link.href}>
                <Link
                  href={link.href}
                  aria-current={pathname === link.href ? "page" : undefined}
                  className={linkClass}
                >
                  {link.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <div className="flex max-w-3xl min-w-0 flex-1 flex-col gap-6">{children}</div>
      </div>
    </div>
  );
}
