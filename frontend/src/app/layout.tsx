import type { Metadata } from "next";
import "./globals.css";
import { SideNav, MobileNav } from "@/components/SideNav";

export const metadata: Metadata = {
  title: "Emmet — Sourcing Workspace",
  description: "AI-assisted sourcing platform for high-mix, low-volume procurement",
  icons: { icon: "/icon.svg" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="flex min-h-screen bg-[var(--paper)]">
          <SideNav />
          <div className="flex min-w-0 flex-1 flex-col">
            <MobileNav />
            <main className="min-w-0 flex-1">{children}</main>
          </div>
        </div>
      </body>
    </html>
  );
}
