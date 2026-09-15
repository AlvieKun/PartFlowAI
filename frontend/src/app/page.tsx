"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { DashboardStats, SourcingRequest } from "@/types";
import { ObjectStat, ProvenanceTag, StateChip, PageHeader, SectionLabel } from "@/components/PartFlowPrimitives";
import { ConceptIcons, CloudMarkOutline } from "@/components/EmmetIcons";

const STATUS_LABELS: Record<string, string> = {
  draft: "Drafting", requirements_extracted: "Requirements ready", suppliers_found: "Suppliers found",
  rfqs_sent: "RFQs out", responses_received: "Responses in", quotes_normalized: "Quotes normalized",
  bids_leveled: "Bids leveled", recommendation_ready: "Decision ready", approved: "Approved",
  po_drafted: "PO drafted", completed: "Completed",
};

/** Which concrete next action the user should take for a request. */
const NEXT_ACTION: Record<string, string> = {
  draft: "Review extracted requirements",
  requirements_extracted: "Discover suppliers",
  suppliers_found: "Select suppliers & dispatch RFQs",
  rfqs_sent: "Track supplier responses",
  responses_received: "Review extracted quotes",
  quotes_normalized: "Review quotes & exceptions",
  bids_leveled: "Review recommendation",
  recommendation_ready: "Approve or reject award",
  approved: "Generate draft PO",
  po_drafted: "Export PO & finalize",
};

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [requests, setRequests] = useState<SourcingRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getDashboard(), api.listRequests()])
      .then(([nextStats, nextRequests]) => { setStats(nextStats); setRequests(nextRequests); })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load sourcing operations."))
      .finally(() => setLoading(false));
  }, []);

  const active = useMemo(() => requests.filter((r) => r.status !== "completed"), [requests]);
  const completed = useMemo(() => requests.filter((r) => r.status === "completed"), [requests]);

  if (loading) {
    return (
      <div className="flex min-h-full items-center justify-center">
        <div className="flex items-center gap-3 text-[var(--ink-faint)]">
          <CloudMarkOutline size={22} className="animate-pulse" />
          <span className="data-mono">Connecting workspace…</span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-full">
      <PageHeader
        context="WORKSPACE"
        title="What needs your attention"
        sub="ordered by what blocks progress"
        action={
          <Link
            href="/new"
            className="inline-flex items-center gap-2 rounded-md bg-[var(--foreground)] px-3.5 py-2 text-sm font-medium text-white hover:bg-[var(--terracotta-hover)]"
          >
            <ConceptIcons.requirement size={14} /> New sourcing request
          </Link>
        }
      />

      <main className="mx-auto max-w-[1400px] px-6 py-6 md:px-8">
        {error && (
          <div role="alert" className="mb-6 rounded-md border border-[var(--red)]/30 bg-[var(--red-soft)] px-4 py-3 text-sm text-[var(--red-ink)]">{error}</div>
        )}

        {/* Work queue — the dashboard IS the attention list */}
        <section className="mb-8">
          <SectionLabel>NEEDS ATTENTION</SectionLabel>
          {stats?.alerts?.length ? (
            <div className="divide-y divide-[var(--line-soft)] rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
              {stats.alerts.map((alert, index) => (
                <Link key={index} href={`/sourcing/${alert.sourcing_request_id}`} className="group flex items-center gap-3 px-4 py-3 hover:bg-[var(--paper-low)]">
                  <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-md border ${
                    alert.severity === "high" ? "border-[var(--red)]/30 bg-[var(--red-soft)] text-[var(--red-ink)]"
                    : alert.severity === "medium" ? "border-[var(--amber)]/40 bg-[var(--amber-soft)] text-[var(--amber-ink)]"
                    : "border-[var(--line)] bg-[var(--paper-low)] ink-muted"}`}>
                    {alert.type === "exception" ? <ConceptIcons.exception size={12} /> : alert.type === "overdue" ? <ConceptIcons.time size={12} /> : <ConceptIcons.quote size={12} />}
                  </span>
                  <span className="flex-1 text-sm">{alert.message}</span>
                  <span className="data-mono hidden ink-faint group-hover:inline md:block">{alert.sourcing_request_title}</span>
                  <span className="text-[var(--line)] transition-transform group-hover:translate-x-0.5">→</span>
                </Link>
              ))}
            </div>
          ) : active.length ? (
            <div className="rounded-lg border border-dashed border-[var(--line-soft)] px-4 py-6 text-sm ink-faint">No blockers — every active request is waiting on its next scheduled step.</div>
          ) : (
            <div className="rounded-lg border border-dashed border-[var(--line-soft)] px-4 py-6 text-sm ink-faint">Nothing in flight. Start by importing an RFQ or BOM.</div>
          )}
        </section>

        {/* Compact object stats — a row, not a card grid */}
        <section className="mb-8 grid grid-cols-2 divide-[var(--line-soft)] rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] sm:grid-cols-3 md:grid-cols-5 md:divide-x">
          <ObjectStat icon="rfq" label="Active RFQs" value={stats?.active ?? active.length} />
          <ObjectStat icon="time" label="Awaiting responses" value={stats?.awaiting_responses ?? 0} tone={stats?.awaiting_responses ? "warn" : "neutral"} />
          <ObjectStat icon="review" label="Ready for review" value={stats?.ready_for_review ?? 0} tone={stats?.ready_for_review ? "info" : "neutral"} />
          <ObjectStat icon="approval" label="Completed" value={stats?.completed ?? 0} tone="ok" />
          <ObjectStat icon="exception" label="Open exceptions" value={(stats?.alerts ?? []).filter((a) => a.type === "exception").length} tone={(stats?.alerts ?? []).some((a) => a.type === "exception") ? "fail" : "neutral"} />
        </section>

        {/* Active RFQ rows */}
        <section className="mb-8">
          <SectionLabel>ACTIVE RFQs · {active.length}</SectionLabel>
          {active.length ? (
            <div className="divide-y divide-[var(--line-soft)] rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
              {active.map((request) => (
                <Link key={request.id} href={`/sourcing/${request.id}`} className="group grid gap-2 px-4 py-3.5 hover:bg-[var(--paper-low)] md:grid-cols-[minmax(0,1fr)_170px_190px_20px] md:items-center">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-medium">{request.title}</div>
                    <div className="data-mono ink-faint">{request.rfq_number || request.id.slice(0, 8).toUpperCase()} · opened {new Date(request.created_at).toLocaleDateString()}</div>
                  </div>
                  <div><StateChip tone={statusTone(request.status)}>{STATUS_LABELS[request.status] || request.status}</StateChip></div>
                  <div className="text-xs ink-muted">
                    <span className="label-caps mr-1.5 ink-faint">next</span>{NEXT_ACTION[request.status] || "Review workspace"}
                  </div>
                  <span className="hidden text-[var(--line)] transition-transform group-hover:translate-x-0.5 md:block">→</span>
                </Link>
              ))}
            </div>
          ) : (
            <EmptyWorkspace />
          )}
        </section>

        {/* Recent decisions — quiet ledger */}
        {completed.length > 0 && (
          <section>
            <SectionLabel>COMPLETED DECISIONS · {completed.length}</SectionLabel>
            <div className="divide-y divide-[var(--line-soft)] rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
              {completed.map((request) => (
                <Link key={request.id} href={`/sourcing/${request.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-[var(--paper-low)]">
                  <div className="min-w-0">
                    <div className="truncate text-sm">{request.title}</div>
                    <div className="data-mono ink-faint">{request.rfq_number || request.id.slice(0, 8).toUpperCase()}</div>
                  </div>
                  <div className="flex items-center gap-3">
                    <ProvenanceTag kind="human" />
                    <span className="data-mono ink-faint">{new Date(request.updated_at || request.created_at).toLocaleDateString()}</span>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

function statusTone(status: string): "neutral" | "info" | "ok" | "warn" | "fail" {
  if (["recommendation_ready", "approved", "po_drafted"].includes(status)) return "ok";
  if (["rfqs_sent", "responses_received"].includes(status)) return "warn";
  if (["quotes_normalized", "bids_leveled"].includes(status)) return "info";
  return "neutral";
}

function EmptyWorkspace() {
  return (
    <div className="rounded-lg border border-dashed border-[var(--line-soft)] px-6 py-12 text-center">
      <CloudMarkOutline size={28} className="mx-auto mb-3 text-[var(--line)]" />
      <div className="text-sm font-medium">No active sourcing requests</div>
      <div className="mt-1 text-sm ink-faint">Import an RFQ email, BOM, or paste requirements — Emmet structures the rest.</div>
      <Link href="/new" className="mt-4 inline-flex items-center gap-2 rounded-md border border-[var(--line)] bg-[var(--paper-bright)] px-3.5 py-2 text-sm font-medium hover:border-[var(--foreground)]">
        <ConceptIcons.requirement size={14} /> Start intake
      </Link>
    </div>
  );
}
