"use client";
import { TimelineEvent } from "@/types";

const STEPS = ["RFQ Uploaded", "Requirements Extracted", "Suppliers Found", "RFQs Generated (Simulated)", "Responses Received", "Quotes Normalized", "Bids Leveled", "Recommendation Ready", "Supplier Approved", "PO Drafted"];
export function Timeline({ events }: { events: TimelineEvent[] }) {
  const done = new Set(events.map((event) => event.event));
  return <div className="w-full overflow-hidden"><div className="grid grid-cols-2 gap-y-4 sm:grid-cols-5 lg:grid-cols-10">{STEPS.map((step, index) => <div key={step} className="flex min-w-0 items-start gap-2 pr-2"><div className={`mt-1 h-2.5 w-2.5 shrink-0 ${done.has(step) ? "bg-[var(--terracotta)]" : "border border-[var(--line)]"}`} /><div><div className={`label-caps leading-tight ${done.has(step) ? "terracotta" : "ink-muted"}`}>{String(index + 1).padStart(2, "0")}</div><div className={`mt-1 text-xs leading-tight ${done.has(step) ? "text-[var(--foreground)]" : "ink-muted"}`}>{step}</div></div></div>)}</div></div>;
}
