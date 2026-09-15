"use client";

/**
 * BidVisuals — optional visual layers over the authoritative bid table.
 *
 * TradeoffCanvas: the Stitch "tradeoff surface" — landed cost (x) vs lead time
 * (y) plane with fine grid, hover inspector, and watermarked quadrants.
 * Color maps technical confidence: emerald = compliant, amber = warnings,
 * crimson = failures. Position is always real data.
 * CostComposition: stacked normalized-cost components per supplier.
 * PriceBreakChart: unit price vs quantity with applicable tier highlighted.
 */

import { useMemo, useState } from "react";
import type { BidLevelingRow, PriceBreakAnalysis } from "@/types";
import { StateChip } from "./PartFlowPrimitives";
import { ConceptIcons } from "./EmmetIcons";

/* ------------------------------------------------------------------ */
/* Tradeoff surface — cost × lead time                                 */
/* ------------------------------------------------------------------ */

export function TradeoffCanvas({ rows }: { rows: BidLevelingRow[] }) {
  const [hover, setHover] = useState<string | null>(null);

  const points = useMemo(
    () =>
      rows
        .filter((r) => r.normalized_unit_cost != null && r.lead_time_days != null)
        .map((r) => ({
          id: r.supplier_id,
          name: r.supplier_name,
          cost: r.normalized_unit_cost as number,
          lead: r.lead_time_days as number,
          tech: r.technical_status,
          risk: r.exceptions_open + (r.quote_expired ? 2 : 0) + (r.completeness && !r.completeness.complete ? 1 : 0),
          best: r.best_normalized,
          expired: r.quote_expired,
          estimate: r.normalized_cost_is_estimate,
          warnings: r.warnings,
          moq: r.moq,
          location: r.supplier_location,
        })),
    [rows],
  );

  if (points.length < 2) {
    return (
      <div className="rounded-lg border border-dashed border-[var(--line-soft)] p-8 text-center text-sm ink-faint">
        The tradeoff surface needs at least two quotes with normalized cost and lead time. It appears automatically once comparable quotes are in.
      </div>
    );
  }

  const costs = points.map((p) => p.cost);
  const leads = points.map((p) => p.lead);
  const minC = Math.min(...costs), maxC = Math.max(...costs);
  const minL = Math.min(...leads), maxL = Math.max(...leads);
  const padC = Math.max((maxC - minC) * 0.18, 0.5);
  const padL = Math.max((maxL - minL) * 0.18, 1);
  const loC = minC - padC, hiC = maxC + padC;
  const loL = Math.max(minL - padL, 0), hiL = maxL + padL;
  const x = (c: number) => 8 + ((c - loC) / (hiC - loC)) * 82; // %, padded
  const y = (l: number) => 82 - ((l - loL) / (hiL - loL)) * 70;

  const bestCost = points.reduce((a, b) => (a.cost <= b.cost ? a : b));
  const bestLead = points.reduce((a, b) => (a.lead <= b.lead ? a : b));

  const techColor = (t: string | null) =>
    t === "pass" ? "bg-[var(--lime)]" : t === "warning" ? "bg-[var(--amber)]" : t === "fail" ? "bg-[var(--red)]" : "bg-[var(--ink-faint)]";

  const hoveredPoint = points.find((p) => p.id === hover);

  return (
    <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line-soft)] px-4 py-2.5">
        <div>
          <div className="text-sm font-semibold tracking-tight">Tradeoff surface: normalized cost vs lead time</div>
          <div className="label-caps ink-faint">POSITION = REAL QUOTE DATA · DOT COLOR = TECHNICAL STATUS</div>
        </div>
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-1.5 text-xs ink-muted"><span className="h-2 w-2 rounded-full bg-[var(--lime)]" /> compliant</span>
          <span className="flex items-center gap-1.5 text-xs ink-muted"><span className="h-2 w-2 rounded-full bg-[var(--amber)]" /> warnings</span>
          <span className="flex items-center gap-1.5 text-xs ink-muted"><span className="h-2 w-2 rounded-full bg-[var(--red)]" /> deviation</span>
          <span className="flex items-center gap-1.5 text-xs ink-muted"><span className="h-0.5 w-4 bg-[var(--line)]" /> best-in-axis</span>
        </div>
      </div>

      <div className="relative h-80 select-none">
        {/* fine grid */}
        <svg className="pointer-events-none absolute inset-0 h-full w-full text-[var(--line-soft)]" preserveAspectRatio="none" viewBox="0 0 1000 400">
          <defs>
            <pattern id="tradeoff-grid" width="50" height="40" patternUnits="userSpaceOnUse">
              <path d="M 50 0 L 0 0 0 40" fill="none" stroke="currentColor" strokeWidth="0.75" strokeDasharray="2,3" />
            </pattern>
          </defs>
          <rect fill="url(#tradeoff-grid)" width="1000" height="400" />
        </svg>

        {/* quadrant watermarks */}
        <div className="label-caps pointer-events-none absolute left-4 top-3 text-[var(--ink-faint)]/50">fast · expensive</div>
        <div className="label-caps pointer-events-none absolute bottom-3 left-4 text-[var(--ink-faint)]/50">slow · expensive</div>
        <div className="label-caps pointer-events-none absolute bottom-3 right-4 text-[var(--ink-faint)]/50">slow · cheap</div>
        <div className="label-caps pointer-events-none absolute right-4 top-3 text-[var(--ink-faint)]/60">fast · cheap — ideal</div>

        {/* points */}
        {points.map((p) => {
          const isHover = hover === p.id;
          const isBest = p.id === bestCost.id || p.id === bestLead.id;
          return (
            <button
              key={p.id}
              onMouseEnter={() => setHover(p.id)}
              onMouseLeave={() => setHover(null)}
              onFocus={() => setHover(p.id)}
              onBlur={() => setHover(null)}
              className="absolute -translate-x-1/2 -translate-y-1/2"
              style={{ left: `${x(p.cost)}%`, top: `${y(p.lead)}%` }}
              aria-label={`${p.name}: ${p.cost.toFixed(2)} per unit, ${p.lead} days`}
            >
              <span
                className={`block rounded-full transition-transform ${techColor(p.tech)} ${isHover ? "scale-150" : "scale-100"} ${
                  isBest || isHover ? "ring-2 ring-[var(--foreground)]/25 ring-offset-2 ring-offset-[var(--paper-bright)]" : ""
                } ${p.id === bestCost.id ? "h-3.5 w-3.5" : "h-3 w-3"}`}
              />
              <span className={`label-caps absolute left-1/2 top-4 -translate-x-1/2 whitespace-nowrap ${isHover ? "text-[var(--foreground)]" : "ink-muted"}`}>
                {p.name}
              </span>
            </button>
          );
        })}

        {/* axis labels */}
        <div className="label-caps absolute bottom-1.5 right-6 ink-faint">normalized unit cost →</div>
        <div className="label-caps absolute left-1.5 top-1/2 origin-center -rotate-90 ink-faint">lead time (days) →</div>

        {/* hover inspector */}
        {hoveredPoint && (
          <div className="absolute right-3 top-3 w-60 rounded-md border border-[var(--line)] bg-[var(--paper-bright)] p-3 shadow-[0_4px_12px_-2px_rgba(0,0,0,0.08)]">
            <div className="text-sm font-semibold">{hoveredPoint.name}</div>
            <div className="data-mono ink-faint">{hoveredPoint.location || "location unknown"}</div>
            <div className="mt-2 space-y-1">
              <div className="flex justify-between text-xs"><span className="ink-muted">Normalized unit</span><span className="data-mono num font-medium">{hoveredPoint.cost.toFixed(2)}{hoveredPoint.estimate ? " *" : ""}</span></div>
              <div className="flex justify-between text-xs"><span className="ink-muted">Lead time</span><span className="data-mono num font-medium">{hoveredPoint.lead} days</span></div>
              <div className="flex justify-between text-xs"><span className="ink-muted">MOQ</span><span className="data-mono num font-medium">{hoveredPoint.moq?.toLocaleString() ?? "—"}</span></div>
              <div className="flex justify-between text-xs"><span className="ink-muted">Tech status</span><StateChip tone={hoveredPoint.tech === "pass" ? "ok" : hoveredPoint.tech === "warning" ? "warn" : hoveredPoint.tech === "fail" ? "fail" : "neutral"}>{hoveredPoint.tech || "no data"}</StateChip></div>
              <div className="flex justify-between text-xs"><span className="ink-muted">Risk flags</span><span className="data-mono num font-medium">{hoveredPoint.risk}</span></div>
            </div>
            {hoveredPoint.warnings.length > 0 && (
              <div className="mt-2 border-t border-[var(--line-soft)] pt-2 text-xs text-[var(--amber-ink)]">{hoveredPoint.warnings[0]}</div>
            )}
          </div>
        )}
      </div>

      <div className="border-t border-[var(--line-soft)] bg-[var(--paper-low)] px-4 py-2">
        <div className="data-mono ink-faint">* estimated cost — freight not quoted, incoterm factor applied · ranking in the table remains authoritative</div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Cost composition                                                    */
/* ------------------------------------------------------------------ */

const COST_PARTS: Array<{ key: "base" | "nre" | "tooling" | "setup" | "freight"; label: string; color: string }> = [
  { key: "base", label: "Base price", color: "bg-[var(--terracotta)]" },
  { key: "nre", label: "NRE", color: "bg-[var(--foreground)]" },
  { key: "tooling", label: "Tooling", color: "bg-[var(--amber)]" },
  { key: "setup", label: "Setup", color: "bg-[var(--ink-faint)]" },
  { key: "freight", label: "Freight", color: "bg-[var(--lime)]" },
];

export function CostComposition({ rows }: { rows: BidLevelingRow[] }) {
  const [open, setOpen] = useState<string | null>(null);
  const withCost = rows.filter((r) => r.normalized_unit_cost != null);
  if (!withCost.length) return <div className="rounded-lg border border-dashed border-[var(--line-soft)] p-8 text-center text-sm ink-faint">No normalized costs to compose yet.</div>;

  return (
    <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
      <div className="border-b border-[var(--line-soft)] px-4 py-2.5">
        <div className="text-sm font-semibold tracking-tight">Cost composition per unit</div>
        <div className="label-caps ink-faint">CLICK A COMPONENT FOR ITS SOURCE, CALCULATION & ASSUMPTIONS · MISSING VALUES ARE NEVER COUNTED AS ZERO</div>
      </div>
      <div className="divide-y divide-[var(--line-soft)]">
        {withCost.map((r) => {
          const parts = COST_PARTS.map((p) => ({
            ...p,
            value:
              p.key === "base" ? (r.unit_price ?? 0)
              : p.key === "nre" ? (r.nre ?? 0)
              : p.key === "tooling" ? (r.tooling ?? 0)
              : p.key === "setup" ? (r.setup_fee ?? 0)
              : (r.freight ?? 0),
            missing: p.key !== "base" && r[p.key as "nre" | "tooling" | "setup_fee" | "freight"] == null,
            note:
              p.key === "base"
                ? r.applied_price_breaks?.length
                  ? `price break @ ${r.applied_price_breaks[0].qty} units applied`
                  : "quoted unit price (per-unit)"
                : p.key === "freight" && r.freight == null
                  ? "not provided — landed cost uses incoterm factor (estimate)"
                  : "one-time cost, amortized across order quantity",
          }));
          const total = parts.reduce((s, p) => s + p.value, 0) || 1;
          const anyMissing = parts.some((p) => p.missing);
          return (
            <div key={r.supplier_id} className="px-4 py-3">
              <div className="mb-2 flex items-baseline justify-between">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium">{r.supplier_name}</span>
                  {r.best_normalized && <StateChip tone="info">lowest normalized</StateChip>}
                  {anyMissing && <StateChip tone="warn">incomplete</StateChip>}
                </div>
                <span className="data-mono num text-sm font-semibold">{r.normalized_unit_cost?.toFixed(2)} {r.currency || ""}/unit</span>
              </div>
              <div className="flex h-4 w-full overflow-hidden rounded-sm border border-[var(--line-soft)]">
                {parts.filter((p) => p.value > 0).map((p) => (
                  <button
                    key={p.key}
                    title={`${p.label}: ${p.value}`}
                    onClick={() => setOpen(open === `${r.supplier_id}-${p.key}` ? null : `${r.supplier_id}-${p.key}`)}
                    className={`${p.color} h-full opacity-85 hover:opacity-100`}
                    style={{ width: `${(p.value / total) * 100}%` }}
                    aria-label={`${p.label} ${p.value}`}
                  />
                ))}
              </div>
              {open?.startsWith(r.supplier_id) && (
                <div className="mt-2 space-y-1 border-l-2 border-[var(--line-soft)] pl-3">
                  {parts.filter((p) => p.value > 0).map((p) => (
                    <div key={p.key} className="flex items-baseline gap-2 text-xs">
                      <span className={`inline-block h-2 w-2 ${p.color}`} />
                      <span className="data-mono num w-24">{p.label}</span>
                      <span className="data-mono num w-20">{p.value.toFixed(2)}</span>
                      <span className="ink-faint">{p.note}</span>
                    </div>
                  ))}
                  {parts.filter((p) => p.missing).length > 0 && (
                    <div className="pt-1 text-xs text-[var(--amber-ink)]">Not provided by supplier: {parts.filter((p) => p.missing).map((p) => p.label).join(", ")} — excluded from the comparison rather than assumed zero.</div>
                  )}
                  {r.warnings.length > 0 && <div className="pt-1 text-xs text-[var(--amber-ink)]">{r.warnings.join(" · ")}</div>}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Price-break chart                                                   */
/* ------------------------------------------------------------------ */

export function PriceBreakChart({ analyses }: { analyses: PriceBreakAnalysis[] }) {
  const usable = analyses.filter((a) => a.applied_tier || a.next_tier);
  if (!usable.length) return <div className="rounded-lg border border-dashed border-[var(--line-soft)] p-8 text-center text-sm ink-faint">No price-break data was provided on the received quotes.</div>;
  return (
    <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
      <div className="border-b border-[var(--line-soft)] px-4 py-2.5">
        <div className="text-sm font-semibold tracking-tight">Price breaks & MOQ economics</div>
        <div className="label-caps ink-faint">UNIT PRICE vs QUANTITY · APPLICABLE TIER SOLID · NEXT TIER OUTLINED</div>
      </div>
      <div className="divide-y divide-[var(--line-soft)]">
        {usable.map((a) => {
          const tiers = [a.applied_tier, a.next_tier].filter(Boolean) as Array<{ qty: number; unit_price: number }>;
          const maxQ = Math.max(...tiers.map((t) => t.qty), a.current_quantity);
          const minP = Math.min(...tiers.map((t) => t.unit_price));
          const maxP = Math.max(...tiers.map((t) => t.unit_price));
          const px = (q: number) => 10 + (q / Math.max(maxQ, 1)) * 78;
          const py = (p: number) => (maxP === minP ? 50 : 20 + ((p - minP) / (maxP - minP)) * 55);
          return (
            <div key={`${a.supplier_id}-${a.requirement_id ?? "agg"}`} className="px-4 py-3">
              <div className="mb-1 flex flex-wrap items-baseline justify-between gap-2">
                <div className="flex items-center gap-2 text-sm font-medium">
                  <ConceptIcons.cost size={13} className="ink-faint" />
                  {a.supplier_name}
                  {a.part_number && <span className="data-mono ink-faint">{a.part_number}</span>}
                </div>
                <div className="data-mono num text-xs">
                  current qty {a.current_quantity.toLocaleString()} → <span className="font-semibold">{a.applicable_unit_price?.toFixed(2) ?? "—"}/unit</span>
                </div>
              </div>
              <div className="relative h-24">
                {tiers.map((t) => (
                  <div key={t.qty} className="absolute -translate-x-1/2 -translate-y-1/2" style={{ left: `${px(t.qty)}%`, top: `${py(t.unit_price)}%` }}>
                    <span className={`block h-2.5 w-2.5 rounded-full ${t.qty === a.applied_tier?.qty ? "bg-[var(--terracotta)]" : "border border-[var(--line)] bg-[var(--paper-bright)]"}`} />
                    <span className="data-mono absolute left-1/2 top-3.5 -translate-x-1/2 whitespace-nowrap ink-faint">
                      {t.qty.toLocaleString()} → {t.unit_price.toFixed(2)}
                    </span>
                  </div>
                ))}
                {/* current-quantity marker */}
                <div className="absolute bottom-0 h-full" style={{ left: `${px(a.current_quantity)}%` }}>
                  <span className="label-caps absolute bottom-0 left-1/2 -translate-x-1/2 whitespace-nowrap text-[var(--terracotta-ink)]">▼ now</span>
                </div>
                {a.next_tier && a.extra_units_for_next_tier != null && (
                  <div className="absolute right-0 top-0 text-xs text-[var(--amber-ink)]">
                    +{a.extra_units_for_next_tier.toLocaleString()} units → {a.next_tier.unit_price.toFixed(2)}/unit (saves {a.unit_savings_at_next_tier?.toFixed(2)}/unit — user decides)
                  </div>
                )}
              </div>
              {a.next_tier && a.next_tier.qty > 0 && (
                <div className="h-1 w-full bg-[var(--paper-low)]"><div className="h-1 bg-[var(--terracotta)]" style={{ width: `${Math.min(100, (a.current_quantity / a.next_tier.qty) * 100)}%` }} /></div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
