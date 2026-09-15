"use client";

/**
 * VisualReview — the decision-shaped interactions:
 *   ExceptionBranch   REQUIRED → OFFERED → ⚠ DEVIATION → REVIEW, compact.
 *   TraceabilityStrip drawing → requirement → supplier response → compliance.
 *   DecisionTrail     vertical sourcing timeline; nodes open their evidence.
 */

import { useState } from "react";
import Link from "next/link";
import type { Requirement, TechnicalException, AuditEvent, Attachment } from "@/types";
import { StateChip } from "./PartFlowPrimitives";
import { ConceptIcons } from "./EmmetIcons";

/* ------------------------------------------------------------------ */
/* Exception branch                                                    */
/* ------------------------------------------------------------------ */

export function ExceptionBranch({ exc, onDecide, busy }: {
  exc: TechnicalException;
  onDecide?: (decision: "approved" | "rejected" | "clarification_requested") => void;
  busy?: boolean;
}) {
  const isFail = exc.severity === "fail";
  return (
    <div className={`border ${isFail ? "border-[var(--red)]/30 bg-[var(--red-soft)]" : "border-[var(--amber)]/40 bg-[var(--amber-soft)]"}`}>
      <div className="flex flex-wrap items-start justify-between gap-3 p-4">
        <div>
          <div className="data-mono ink-muted">
            {exc.exception_number || "EX"} · {exc.part_number || "BOM"} · <span className="ink-faint">{isFail ? "DEVIATION" : "WARNING"}</span>
          </div>
          {/* the branch — required vs offered rendered as a procurement diff */}
          <div className="mt-3 space-y-1.5">
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="label-caps w-20 shrink-0 ink-faint">field</span>
              <span className="data-mono">{exc.field || "specification"}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="label-caps w-20 shrink-0 ink-faint">required</span>
              <span className={isFail ? "diff-req" : "diff-req diff-req-warn"}>{exc.required_value || "—"}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="label-caps w-20 shrink-0 ink-faint">offered</span>
              <span className={isFail ? "diff-off" : "diff-off diff-off-warn"}>{exc.quoted_value || "not provided"}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <span className={`inline-flex items-center gap-1.5 border px-2 py-0.5 ${isFail ? "border-[var(--red)]/50 text-[var(--red-ink)]" : "border-[var(--amber)] text-[var(--amber-ink)]"}`}>
                <ConceptIcons.exception size={12} />
                <span className="label-caps">{isFail ? "deviation" : "warning"} — engineering review</span>
              </span>
            </div>
          </div>
          {exc.supplier_note && <div className="mt-2 max-w-xl text-sm ink-muted">Supplier note: &ldquo;{exc.supplier_note}&rdquo;</div>}
        </div>
        <div className="text-right">
          <StateChip tone={isFail ? "fail" : "warn"}>{exc.status.replace("_", " ")}</StateChip>
        </div>
      </div>
      {exc.status === "awaiting_review" && onDecide ? (
        <div className="flex flex-wrap gap-2 border-t border-black/5 p-3">
          <button disabled={busy} onClick={() => onDecide("approved")} className="label-caps border border-[var(--lime-ink)]/40 bg-[var(--paper-bright)] px-3 py-1.5 text-[var(--lime-ink)] hover:bg-[var(--lime-soft)] disabled:opacity-40">Approve exception</button>
          <button disabled={busy} onClick={() => onDecide("rejected")} className="label-caps border border-[var(--red)]/40 bg-[var(--paper-bright)] px-3 py-1.5 text-[var(--red-ink)] hover:bg-[var(--red-soft)] disabled:opacity-40">Reject</button>
          <button disabled={busy} onClick={() => onDecide("clarification_requested")} className="label-caps border border-[var(--line)] bg-[var(--paper-bright)] px-3 py-1.5 ink-muted hover:border-[var(--foreground)] disabled:opacity-40">Request clarification</button>
        </div>
      ) : (
        <div className="label-caps border-t border-black/5 p-3 ink-faint">
          {exc.status.replace("_", " ")}{exc.reviewer ? ` by ${exc.reviewer}` : ""}{exc.decided_at ? ` · ${new Date(exc.decided_at).toLocaleString()}` : ""}{exc.decision_comment ? ` · ${exc.decision_comment}` : ""}
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Requirement traceability                                            */
/* ------------------------------------------------------------------ */

export function TraceabilityStrip({ requirement, attachments, quoteLines }: {
  requirement: Requirement;
  attachments: Attachment[];
  quoteLines: Array<{ supplier_part_name: string | null; match_status: string; unit_price: number | null; technical_status: string | null }>;
}) {
  const source = attachments.find((a) => a.requirement_id === requirement.id) ||
    (requirement.drawing_reference ? attachments.find((a) => a.filename.toLowerCase().includes(requirement.drawing_reference!.toLowerCase())) : undefined);
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <div className={`flex items-center gap-1.5 border px-2.5 py-1.5 ${source ? "border-[var(--line)] bg-[var(--paper-bright)]" : "border-dashed border-[var(--line-soft)] ink-faint"}`}>
        <ConceptIcons.drawing size={13} />
        {source ? <span className="data-mono">{source.filename}</span> : <span className="label-caps">no drawing</span>}
      </div>
      <span className="text-[var(--line)]">→</span>
      <div className="flex items-center gap-1.5 border border-[var(--line)] bg-[var(--paper-bright)] px-2.5 py-1.5">
        <ConceptIcons.requirement size={13} className="ink-muted" />
        <span className="data-mono">{requirement.part_number || requirement.item}</span>
        <span className="data-mono ink-faint">qty {requirement.quantity.toLocaleString()}</span>
      </div>
      <span className="text-[var(--line)]">→</span>
      {quoteLines.length ? quoteLines.map((l, i) => (
        <div key={i} className="flex items-center gap-1.5 border border-[var(--line)] bg-[var(--paper-bright)] px-2.5 py-1.5">
          <ConceptIcons.quote size={13} className="ink-muted" />
          <span className="data-mono">{l.supplier_part_name || "line"}</span>
          <StateChip tone={l.technical_status === "pass" ? "ok" : l.technical_status === "fail" ? "fail" : l.technical_status === "warning" ? "warn" : "neutral"}>
            {l.technical_status || "no data"}
          </StateChip>
        </div>
      )) : (
        <div className="border border-dashed border-[var(--line-soft)] px-2.5 py-1.5"><span className="label-caps ink-faint">awaiting responses</span></div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Decision trail                                                      */
/* ------------------------------------------------------------------ */

export interface TrailNode {
  key: string;
  label: string;
  icon: keyof typeof ConceptIcons;
  done: boolean;
  detail?: string;
  href?: string;
  audit?: AuditEvent[];
}

export function DecisionTrail({ nodes }: { nodes: TrailNode[] }) {
  const [openKey, setOpenKey] = useState<string | null>(null);
  return (
    <div className="border border-[var(--line-soft)] bg-[var(--paper-bright)]">
      <div className="border-b border-[var(--line-soft)] px-4 py-2.5">
        <div className="label-caps ink-faint">DECISION TRAIL — SELECT A NODE FOR ITS EVIDENCE</div>
      </div>
      <div className="p-4">
        {nodes.map((node, index) => {
          const Icon = ConceptIcons[node.icon];
          const isOpen = openKey === node.key;
          return (
            <div key={node.key}>
              <button
                onClick={() => setOpenKey(isOpen ? null : node.key)}
                className={`group flex w-full items-center gap-3 py-2 text-left ${node.done ? "" : "opacity-45"}`}
              >
                <span className={`flex h-7 w-7 items-center justify-center border ${node.done ? "border-[var(--foreground)] bg-[var(--foreground)] text-white" : "border-[var(--line)] bg-[var(--paper-bright)]"}`}>
                  <Icon size={13} />
                </span>
                <span className="relative flex-1">
                  <span className={`text-sm font-medium ${node.done ? "" : "ink-faint"}`}>{node.label}</span>
                  {node.detail && <span className="data-mono ml-2 ink-faint">{node.detail}</span>}
                  {/* connector */}
                  {index < nodes.length - 1 && <span className={`absolute left-3.5 top-8 h-4 w-px ${node.done && nodes[index + 1].done ? "bg-[var(--foreground)]" : "bg-[var(--line-soft)]"}`} />}
                </span>
                {node.href && node.done && <Link href={node.href} onClick={(e) => e.stopPropagation()} className="label-caps ink-faint opacity-0 transition-opacity group-hover:opacity-100">open →</Link>}
              </button>
              {isOpen && (
                <div className="mb-2 ml-10 border-l-2 border-[var(--line-soft)] pl-3">
                  {node.audit && node.audit.length ? (
                    <div className="space-y-1">
                      {node.audit.map((event) => (
                        <div key={event.id} className="text-xs">
                          <span className="data-mono ink-muted">{event.event_type}</span>
                          <span className="ml-2 ink-muted">{event.description}</span>
                          <span className="data-mono ml-2 ink-faint">{event.actor} · {event.created_at ? new Date(event.created_at).toLocaleString() : ""}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-xs ink-faint">
                      {node.done ? "Completed — no granular audit events recorded for this stage." : "Not reached yet."}
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
