import Link from "next/link";
import { MeMenu } from "./MeMenu";

/** Top bar of the dashboard and /me (contracts/ui.md §4). */
export function AppHeader() {
  return (
    <header className="flex min-h-14 items-center justify-between gap-4 border-b border-subtle bg-paper px-4">
      <Link
        href="/"
        className="inline-flex min-h-11 items-center font-serif text-lg leading-normal lg:min-h-9"
      >
        Story Studio
      </Link>
      <MeMenu />
    </header>
  );
}
