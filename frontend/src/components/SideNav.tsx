"use client";

/**
 * SideNav — the workflow-grouped, sticky primary navigation.
 * Client component so active states follow the real pathname.
 * Sections mirror the sourcing lifecycle so the product explains itself:
 * Overview → Sourcing → Suppliers → Commercial → Review → Decisions → System.
 * All destinations are real routes or real in-workspace tabs — nothing fake.
 */

import Link from "next/link";
import { usePathname } from "next/navigation";
import { CloudMark, ConceptIcons, type ConceptIconKey } from "./EmmetIcons";

type NavItem = { href: string; label: string; icon: ConceptIconKey; active?: (path: string) => boolean };
type NavGroup = { section: string; items: NavItem[] };

const NAV: NavGroup[] = [
  {
    section: "Workspace",
    items: [{ href: "/", label: "Overview", icon: "scales", active: (p) => p === "/" }],
  },
  {
    section: "Sourcing",
    items: [
      { href: "/new", label: "New intake", icon: "requirement", active: (p) => p === "/new" },
      { href: "/#workspace-requests", label: "Active RFQs", icon: "rfq" },
      { href: "/#workspace-requests", label: "Requirements / BOMs", icon: "bom" },
    ],
  },
  {
    section: "Suppliers",
    items: [
      { href: "/#workspace-requests", label: "Suppliers", icon: "supplier" },
      { href: "/#workspace-requests", label: "Approved suppliers", icon: "approval" },
    ],
  },
  {
    section: "Commercial",
    items: [
      { href: "/#workspace-requests", label: "Quotes", icon: "quote" },
      { href: "/#workspace-requests", label: "Bid leveling", icon: "scales" },
      { href: "/#workspace-requests", label: "Award scenarios", icon: "award" },
    ],
  },
  {
    section: "Review",
    items: [
      { href: "/#workspace-requests", label: "Exceptions", icon: "exception" },
      { href: "/#workspace-requests", label: "Recommendations", icon: "compass" },
    ],
  },
  {
    section: "Decisions",
    items: [
      { href: "/#workspace-requests", label: "Awards & approvals", icon: "approval" },
      { href: "/#workspace-requests", label: "Draft POs", icon: "po" },
    ],
  },
  {
    section: "System",
    items: [{ href: "/connections", label: "Connections", icon: "plug", active: (p) => p === "/connections" }],
  },
];

export function SideNav() {
  const pathname = usePathname() || "/";

  return (
    <aside className="sticky top-0 hidden h-screen w-52 flex-shrink-0 flex-col border-r border-[var(--line-soft)] bg-[var(--paper-bright)] md:flex">
      <div className="flex h-14 flex-shrink-0 items-center gap-2 border-b border-[var(--line-soft)] px-4">
        <Link href="/" className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-[4px] bg-[var(--foreground)] text-white">
            <CloudMark size={14} />
          </span>
          <span className="text-sm font-semibold lowercase tracking-tight">emmet</span>
        </Link>
        <span className="label-caps ml-auto border border-[var(--line)] px-1 py-0.5 ink-faint">MVP</span>
      </div>

      <nav className="scroll-fine flex-1 overflow-y-auto px-2 py-3">
        {NAV.map((group) => (
          <div key={group.section} className="mb-3.5">
            <div className="label-caps mb-1 px-2 ink-faint">{group.section}</div>
            {group.items.map((item) => {
              const Icon = ConceptIcons[item.icon];
              const isActive = item.active?.(pathname) ?? false;
              return (
                <Link
                  key={`${item.href}-${item.label}`}
                  href={item.href}
                  className={`flex items-center gap-2 rounded-md px-2 py-[5px] text-[13px] leading-5 ${
                    isActive
                      ? "bg-[var(--paper-low)] font-medium text-[var(--foreground)]"
                      : "ink-muted hover:bg-[var(--paper-low)] hover:text-[var(--foreground)]"
                  }`}
                >
                  <Icon size={13} className={isActive ? "" : "ink-faint"} />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      <div className="flex-shrink-0 border-t border-[var(--line-soft)] px-4 py-3">
        <div className="flex items-start gap-1.5">
          <span className="mt-1 h-1.5 w-1.5 flex-shrink-0 rounded-full bg-[var(--amber)]" />
          <span className="label-caps ink-faint">Suppliers are AI-suggested — not verified</span>
        </div>
      </div>
    </aside>
  );
}

/** Compact top navigation for < md viewports — sticky, minimal. */
export function MobileNav() {
  return (
    <div className="sticky top-0 z-30 flex h-12 items-center gap-3 border-b border-[var(--line-soft)] bg-[var(--paper-bright)]/95 px-4 backdrop-blur md:hidden">
      <Link href="/" className="flex items-center gap-1.5">
        <span className="flex h-5 w-5 items-center justify-center rounded-[3px] bg-[var(--foreground)] text-white">
          <CloudMark size={11} />
        </span>
        <span className="text-sm font-semibold lowercase">emmet</span>
      </Link>
      <nav className="ml-auto flex items-center gap-1 text-[13px]">
        <Link href="/" className="rounded px-2 py-1 ink-muted hover:bg-[var(--paper-low)]">Overview</Link>
        <Link href="/new" className="rounded px-2 py-1 ink-muted hover:bg-[var(--paper-low)]">Intake</Link>
        <Link href="/connections" className="rounded px-2 py-1 ink-muted hover:bg-[var(--paper-low)]">Connections</Link>
      </nav>
    </div>
  );
}
