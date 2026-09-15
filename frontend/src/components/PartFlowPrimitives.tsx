"use client";

import type { ReactNode } from "react";
import { CloudClarityMark, ConceptIcons, type ConceptIconKey } from "./EmmetIcons";

export function TechnicalLabel({ children, accent = false }: { children: ReactNode; accent?: boolean }) {
  return <div className={`label-caps ${accent ? "text-[var(--ink-muted)]" : "ink-muted"}`}>{children}</div>;
}

/** Section label — the single consistent section header across all pages. */
export function SectionLabel({ children, right }: { children: ReactNode; right?: ReactNode }) {
  return (
    <div className="mb-3 flex items-baseline justify-between gap-3">
      <div className="label-caps ink-faint">{children}</div>
      {right && <div className="shrink-0">{right}</div>}
    </div>
  );
}

/**
 * Compact page header — Vercel-style: context line, title, primary action.
 * Replaces oversized hero headers; consumes minimal vertical space.
 */
export function PageHeader({ context, title, sub, action, sticky = true }: {
  context?: ReactNode;
  title: ReactNode;
  sub?: ReactNode;
  action?: ReactNode;
  sticky?: boolean;
}) {
  return (
    <header className={`${sticky ? "sticky top-0 z-20 " : ""}border-b border-[var(--line-soft)] bg-[var(--paper-bright)]/95 px-6 py-3.5 backdrop-blur md:px-8`}>
      <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          {context && <div className="label-caps mb-0.5 ink-faint">{context}</div>}
          <div className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5">
            <h1 className="truncate text-[15px] font-semibold tracking-tight">{title}</h1>
            {sub && <div className="data-mono ink-faint">{sub}</div>}
          </div>
        </div>
        {action && <div className="flex flex-shrink-0 items-center gap-2">{action}</div>}
      </div>
    </header>
  );
}

/** Button primitive — three intents, one consistent look. */
export function Button({ intent = "secondary", size = "md", className = "", ...props }: React.ButtonHTMLAttributes<HTMLButtonElement> & { intent?: "primary" | "secondary" | "ghost"; size?: "sm" | "md" }) {
  const base = `inline-flex items-center justify-center gap-1.5 rounded-md font-medium disabled:cursor-not-allowed disabled:opacity-40 ${
    size === "sm" ? "px-2.5 py-1 text-xs" : "px-3.5 py-2 text-sm"
  }`;
  const intents = {
    primary: "bg-[var(--foreground)] text-white hover:bg-[var(--terracotta-hover)]",
    secondary: "border border-[var(--line)] bg-[var(--paper-bright)] text-[var(--foreground)] hover:border-[var(--foreground)]",
    ghost: "ink-muted hover:bg-[var(--paper-low)] hover:text-[var(--foreground)]",
  };
  return <button className={`${base} ${intents[intent]} ${className}`} {...props} />;
}

export function ProvenanceTag({ kind }: { kind: "ai" | "demo" | "simulated" | "human" | "coming" }) {
  const labels = { ai: "AI SUGGESTED", demo: "DEMO DATA", simulated: "SIMULATED", human: "USER CONFIRMED", coming: "COMING LATER" };
  const classes = {
    ai: "border-[var(--amber)]/40 text-[var(--amber-ink)] bg-[var(--amber-soft)]",
    demo: "border-[var(--amber)]/40 text-[var(--amber-ink)] bg-[var(--amber-soft)]",
    simulated: "border-[var(--line)] text-[var(--ink-muted)] bg-[var(--paper-low)]",
    human: "border-[var(--lime-ink)]/30 text-[var(--lime-ink)] bg-[var(--lime-soft)]",
    coming: "border-[var(--line)] text-[var(--ink-faint)] bg-transparent",
  };
  return <span className={`label-caps inline-flex items-center border px-1.5 py-0.5 ${classes[kind]}`}>{labels[kind]}</span>;
}

/** Status pill for object-level state chips (compliant, review, fail…). */
export function StateChip({ tone, children }: { tone: "neutral" | "info" | "ok" | "warn" | "fail"; children: ReactNode }) {
  const classes = {
    neutral: "border-[var(--line)] text-[var(--ink-muted)] bg-[var(--paper-low)]",
    info: "border-[var(--accent)]/30 text-[var(--accent)] bg-[var(--accent-soft)]",
    ok: "border-[var(--lime-ink)]/30 text-[var(--lime-ink)] bg-[var(--lime-soft)]",
    warn: "border-[var(--amber)]/40 text-[var(--amber-ink)] bg-[var(--amber-soft)]",
    fail: "border-[var(--red)]/30 text-[var(--red-ink)] bg-[var(--red-soft)]",
  };
  return <span className={`label-caps inline-flex items-center gap-1 border px-1.5 py-0.5 ${classes[tone]}`}>{children}</span>;
}

export function WorkflowRail({ status }: { status: string }) {
  const stages = [
    ["INTAKE", ["draft"]], ["REQUIREMENTS", ["requirements_extracted"]], ["SUPPLIERS", ["suppliers_found"]],
    ["RFQs", ["rfqs_sent"]], ["RESPONSES", ["responses_received"]], ["QUOTES", ["quotes_normalized", "bids_leveled"]],
    ["DECISION", ["recommendation_ready", "approved"]], ["PO", ["po_drafted", "completed"]],
  ];
  const order = ["draft", "requirements_extracted", "suppliers_found", "rfqs_sent", "responses_received", "quotes_normalized", "bids_leveled", "recommendation_ready", "approved", "po_drafted", "completed"];
  const current = Math.max(0, order.indexOf(status));
  return (
    <div className="grid grid-cols-2 gap-y-3 border-y border-[var(--line-soft)] py-3.5 sm:grid-cols-4 lg:grid-cols-8">
      {stages.map(([label, statuses], index) => {
        const last = Math.max(...(statuses as string[]).map((item) => order.indexOf(item)));
        const complete = current > last;
        const active = (statuses as string[]).includes(status) || (index === 5 && ["quotes_normalized", "bids_leveled"].includes(status));
        return (
          <div key={String(label)} className="flex min-w-0 items-center gap-2 pr-3">
            <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${complete ? "bg-[var(--foreground)]" : active ? "bg-[var(--terracotta)]" : "border border-[var(--line)] bg-[var(--paper-bright)]"}`} />
            <span className={`label-caps truncate ${active ? "text-[var(--terracotta)] font-semibold" : complete ? "text-[var(--foreground)]" : "ink-faint"}`}>{String(label)}</span>
            {index < stages.length - 1 && <span className="hidden h-px flex-1 bg-[var(--line-soft)] lg:block" />}
          </div>
        );
      })}
    </div>
  );
}

export function SpatialObject({ index, label, value, meta, active = false, children }: { index: string; label: string; value: string; meta: string; active?: boolean; children?: ReactNode }) {
  return (
    <div className={`relative border bg-[var(--paper-bright)] p-4 ${active ? "border-[var(--accent)]" : "border-[var(--line-soft)] hover:border-[var(--line)]"}`}>
      <div className="flex items-start justify-between gap-3">
        <TechnicalLabel>{index} / {label}</TechnicalLabel>
        <span className={`mt-0.5 h-1.5 w-1.5 shrink-0 rounded-full ${active ? "bg-[var(--accent)]" : "bg-[var(--line)]"}`} />
      </div>
      <div className="num mt-7 text-lg font-semibold tracking-tight">{value}</div>
      <div className="data-mono mt-1.5 ink-faint">{meta}</div>
      {children}
    </div>
  );
}

/** Compact work-queue stat for the dashboard — icon + count + label, no card bloat. */
export function ObjectStat({ icon, label, value, tone = "neutral" }: { icon: ConceptIconKey | "cloud"; label: string; value: number; tone?: "neutral" | "info" | "ok" | "warn" | "fail" }) {
  const Icon = icon === "cloud" ? CloudClarityMark : ConceptIcons[icon];
  const valueColor = {
    neutral: "text-[var(--foreground)]",
    info: "text-[var(--accent)]",
    ok: "text-[var(--lime-ink)]",
    warn: "text-[var(--amber-ink)]",
    fail: "text-[var(--red-ink)]",
  }[tone];
  return (
    <div className="flex items-center gap-3 border-r border-[var(--line-soft)] px-5 py-4 last:border-0">
      <span className={`flex h-7 w-7 items-center justify-center border border-[var(--line-soft)] bg-[var(--paper-bright)] ${tone === "warn" ? "text-[var(--amber-ink)]" : tone === "fail" ? "text-[var(--red-ink)]" : "ink-muted"}`}>
        <Icon size={14} />
      </span>
      <div>
        <div className={`num text-lg font-semibold leading-tight ${valueColor}`}>{value}</div>
        <div className="label-caps ink-faint">{label}</div>
      </div>
    </div>
  );
}
