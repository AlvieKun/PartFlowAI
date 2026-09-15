"use client";
import { Recommendation } from "@/types";

/**
 * RecommendationCard — the decision object.
 * The AI recommends; the human decides. Evidence-first:
 *   WHY  (+) each supporting fact
 *   RISK (!) each tradeoff
 * Compact, explainable, traceable — no chatbot presentation.
 */
export function RecommendationCard({ recommendation, onApprove, approving }: {
  recommendation: Recommendation;
  onApprove?: () => void;
  approving?: boolean;
}) {
  const approved = recommendation.status === "approved";
  return (
    <article className="border border-[var(--line)] bg-[var(--paper-bright)]">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line-soft)] px-5 py-3.5">
        <div className="flex items-baseline gap-3">
          <span className="label-caps ink-faint">RECOMMENDED SUPPLIER</span>
          <h4 className="text-lg font-semibold tracking-tight">{recommendation.supplier_name}</h4>
        </div>
        <span className={`label-caps border px-1.5 py-0.5 ${approved ? "border-[var(--lime-ink)]/40 text-[var(--lime-ink)]" : "border-[var(--terracotta)]/50 terracotta"}`}>
          {approved ? "USER APPROVED" : "AI SUGGESTED"}
        </span>
      </header>

      <div className="grid gap-0 md:grid-cols-[1.5fr_1fr]">
        {/* WHY — evidence list */}
        <div className="p-5">
          <div className="label-caps mb-2.5 ink-faint">WHY</div>
          <ul className="space-y-1.5">
            {splitWhy(recommendation.reasoning).map((point, i) => (
              <li key={i} className="flex gap-2.5 text-sm">
                <span className="data-mono mt-0.5 shrink-0 text-[var(--lime-ink)]">+</span>
                <span className="ink-muted">{point}</span>
              </li>
            ))}
          </ul>
        </div>
        {/* RISKS */}
        {recommendation.risks?.length ? (
          <div className="border-t border-[var(--line-soft)] bg-[var(--paper-low)]/60 p-5 md:border-l md:border-t-0">
            <div className="label-caps mb-2.5 ink-faint">RISKS</div>
            <ul className="space-y-1.5">
              {recommendation.risks.map((risk, index) => (
                <li key={index} className="flex gap-2.5 text-sm">
                  <span className={`data-mono mt-0.5 shrink-0 ${risk.severity === "high" ? "text-[var(--red-ink)]" : "text-[var(--amber-ink)]"}`}>
                    {risk.severity === "high" ? "!!" : "!"}
                  </span>
                  <span className="ink-muted">{risk.risk}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>

      {recommendation.status !== "approved" && onApprove && (
        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--line-soft)] px-5 py-3">
          <span className="data-mono text-xs ink-faint">CONSEQUENTIAL ACTION — CREATES DRAFT PO</span>
          <div className="flex items-center gap-2">
            <button disabled={approving} onClick={onApprove}
              className="rounded-md bg-[var(--foreground)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--terracotta-hover)] disabled:opacity-40">
              {approving ? "Approving…" : "Approve award →"}
            </button>
          </div>
        </footer>
      )}
    </article>
  );
}

/** Split prose reasoning into discrete evidence points at sentence boundaries. */
function splitWhy(reasoning: string | null | undefined): string[] {
  if (!reasoning) return ["No rationale provided."];
  const parts = reasoning
    .split(/(?<=[.;])\s+(?=[A-Z0-9])/)
    .map((s) => s.trim().replace(/;$/, ""))
    .filter(Boolean);
  return parts.length ? parts : [reasoning];
}
