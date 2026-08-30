import type { Metadata } from "next";
import "./globals.css";
import Link from "next/link";
import { WorkflowRail } from "@/components/PartFlowPrimitives";

export const metadata: Metadata = {
  title: "PartFlow AI — AI Sourcing Agent",
  description: "AI-assisted sourcing platform for high-mix, low-volume procurement",
};

const navItems = [
  { href: "/", label: "Map", icon: "⌖" },
  { href: "/new", label: "Intake", icon: "+" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="flex min-h-screen bg-[var(--paper)]">
          {/* Sidebar */}
          <aside className="hidden w-56 flex-shrink-0 flex-col border-r border-[var(--line-soft)] bg-paper-low md:flex">
            <div className="p-5 border-b border-[var(--line-soft)]">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 bg-[var(--terracotta)] flex items-center justify-center">
                  <span className="text-white text-sm font-bold font-data">PF</span>
                </div>
                <div>
                  <div className="text-sm font-semibold text-[var(--terracotta)] leading-tight">PartFlow</div>
                  <div className="label-caps text-gray-500 leading-tight">Sourcing OS</div>
                </div>
              </div>
            </div>
            <nav className="flex-1 space-y-1 p-3">
              {navItems.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className="flex items-center gap-2.5 px-3 py-2 text-sm text-gray-600 hover:text-[var(--terracotta)] hover:bg-white transition-colors"
                >
                  <span className="text-gray-400 text-base">{item.icon}</span>
                  {item.label}
                </Link>
              ))}
            </nav>
            <div className="p-4 border-t border-[var(--line-soft)] space-y-3">
              <div>
                <div className="label-caps text-gray-500 mb-1.5">AI Provider</div>
                <div className="flex items-center gap-1.5">
                  <div className="w-1.5 h-1.5 bg-[var(--lime)]"></div>
                  <span className="text-xs text-gray-600">Gemini</span>
                </div>
              </div>
              <div>
                <div className="label-caps text-gray-500 mb-1.5">Supplier Status</div>
                <div className="space-y-1">
                  <div className="flex items-center gap-1.5">
                    <div className="w-1.5 h-1.5 bg-amber-400 rounded-full"></div>
                    <span className="text-xs text-gray-500">AI Suggested</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className="w-1.5 h-1.5 bg-gray-300 rounded-full"></div>
                    <span className="text-xs text-gray-500">Verified — Coming later</span>
                  </div>
                </div>
              </div>
            </div>
          </aside>

          {/* Main content */}
          <main className="min-w-0 flex-1 overflow-auto">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
