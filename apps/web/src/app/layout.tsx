import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Toaster } from "@/components/ui/sonner";
import "./globals.css";

export const metadata: Metadata = {
  title: "Story Studio",
  description: "Private studio for story universes.",
  robots: { index: false, follow: false },
};

// Set the theme before first paint (no flash): saved choice, else the system preference.
const THEME_INIT = `(function(){try{var t=localStorage.getItem("studio-theme");if(t!=="light"&&t!=="sepia"&&t!=="dark"){t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}document.documentElement.dataset.theme=t}catch(e){document.documentElement.dataset.theme="light"}})();`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-theme="light" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT }} />
      </head>
      <body className="min-h-screen bg-canvas font-sans text-primary antialiased">
        {children}
        {/* the one toast region (contracts/ui.md §0 Toasts) */}
        <Toaster position="bottom-right" />
      </body>
    </html>
  );
}
