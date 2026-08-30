"use client";

import type { ReactNode } from "react";

export function TechnicalLabel({ children, accent = false }: { children: ReactNode; accent?: boolean }) {
  return <div className={`label-caps ${accent ? "terracotta" : "ink-muted"}`}>{children}</div>;
}

export function ProvenanceTag({ kind }: { kind: "ai" | "demo" | "simulated" | "human" | "coming" }) {
  const labels = { ai: "AI SUGGESTED", demo: "DEMO DATA", simulated: "SIMULATED", human: "USER CONFIRMED", coming: "COMING LATER" };
  const classes = { ai: "border-[#c8a100] text-[#725d00]", demo: "border-[#c8a100] text-[#725d00]", simulated: "border-[var(--line)] ink-muted", human: "border-[var(--lime-ink)] text-[var(--lime-ink)]", coming: "border-[var(--line-soft)] ink-muted" };
  return <span className={`label-caps inline-flex border px-2 py-1 ${classes[kind]}`}>{labels[kind]}</span>;
}

export function WorkflowRail({ status }: { status: string }) {
  const stages = [
    ["INTAKE", ["draft"]], ["REQUIREMENTS", ["requirements_extracted"]], ["SUPPLIERS", ["suppliers_found"]],
    ["RFQs", ["rfqs_sent"]], ["RESPONSES", ["responses_received"]], ["QUOTES", ["quotes_normalized", "bids_leveled"]],
    ["DECISION", ["recommendation_ready", "approved"]], ["PO", ["po_drafted", "completed"]],
  ];
  const order = ["draft", "requirements_extracted", "suppliers_found", "rfqs_sent", "responses_received", "quotes_normalized", "bids_leveled", "recommendation_ready", "approved", "po_drafted", "completed"];
  const current = Math.max(0, order.indexOf(status));
  return <div className="grid grid-cols-2 gap-y-4 border-y border-[var(--line-soft)] py-4 sm:grid-cols-4 lg:grid-cols-8">{stages.map(([label, statuses], index) => { const last = Math.max(...(statuses as string[]).map((item) => order.indexOf(item))); const complete = current > last; const active = (statuses as string[]).includes(status) || (index === 5 && ["quotes_normalized", "bids_leveled"].includes(status)); return <div key={String(label)} className="flex min-w-0 items-center gap-2 pr-3"><span className={`h-2.5 w-2.5 shrink-0 ${complete ? "bg-[var(--terracotta)]" : active ? "bg-[var(--lime)]" : "border border-[var(--line)]"}`} /><span className={`label-caps truncate ${complete || active ? "terracotta" : "ink-muted"}`}>{String(label)}</span>{index < stages.length - 1 && <span className="hidden h-px flex-1 bg-[var(--line-soft)] lg:block" />}</div>; })}</div>;
}

export function SpatialObject({ index, label, value, meta, active = false, children }: { index: string; label: string; value: string; meta: string; active?: boolean; children?: ReactNode }) {
  return <div className={`relative border bg-[var(--paper-bright)] p-4 transition-colors ${active ? "border-[var(--terracotta)]" : "border-[var(--line-soft)] hover:border-[var(--terracotta)]"}`}><div className="flex items-start justify-between gap-3"><TechnicalLabel>{index} / {label}</TechnicalLabel><span className={`h-2 w-2 shrink-0 ${active ? "bg-[var(--lime)]" : "bg-[var(--line-soft)]"}`} /></div><div className="mt-8 text-lg font-semibold">{value}</div><div className="data-mono mt-2 ink-muted">{meta}</div>{children}</div>;
}
