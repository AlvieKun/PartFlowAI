"use client";

/**
 * ScenarioWorkspace — split-award what-if analysis (NOVEL UX 6).
 *
 * Users assemble award scenarios by assigning BOM lines to suppliers, using
 * the REAL matched quote-line prices from the bid-leveling matrix. All math
 * is deterministic and client-side; nothing is saved until a recommendation
 * is approved through the normal flow. If a required line has no priced
 * quote from a supplier, it is shown as "not quoted" — never zero.
 */

import { useMemo, useState } from "react";
import type { BidLevelingRow } from "@/types";
import { StateChip } from "./PartFlowPrimitives";
import { ConceptIcons } from "./EmmetIcons";

interface QuoteLineLike {
  id: string;
  requirement_id: string | null;
  supplier_part_name: string | null;
  unit_price: number | null;
  quantity: number | null;
  currency: string | null;
  lead_time: string | null;
  technical_status: string | null;
}

export interface ScenarioSummary {
  label: string;
  lines: Array<{ part: string; supplier: string; unitPrice: number | null; qty: number; currency: string | null; leadDays: number | null; missing: boolean }>;
  total: number | null;
  currency: string | null;
  suppliersUsed: number;
  worstLeadDays: number | null;
  openExceptions: number;
  missingLines: number;
}

interface Props {
  requirements: Array<{ id: string; part_number: string | null; item: string; quantity: number }>;
  rows: BidLevelingRow[];
  /** recommendation's supplier id — highlighted as "single-award baseline" */
  recommendedSupplierId?: string | null;
  onUseInDecision?: (summary: ScenarioSummary) => void;
}

export function ScenarioWorkspace({ requirements, rows, recommendedSupplierId, onUseInDecision }: Props) {
  // assignment: requirementId -> supplierId | null
  const [assignment, setAssignment] = useState<Record<string, string | null>>({});
  const [compareOpen, setCompareOpen] = useState(false);

  // lines per supplier keyed by requirement
  const linesBySupplierReq = useMemo(() => {
    const map = new Map<string, QuoteLineLike>();
    for (const row of rows) {
      for (const line of ((row as any).lines || []) as QuoteLineLike[]) {
        if (line.requirement_id && line.unit_price != null) {
          // keep the first (cheapest extraction order is not guaranteed; keep any priced line)
          if (!map.has(`${row.supplier_id}::${line.requirement_id}`)) {
            map.set(`${row.supplier_id}::${line.requirement_id}`, line);
          }
        }
      }
    }
    return map;
  }, [rows]);

  const suppliers = rows;
  const priced = (supplierId: string, reqId: string) => linesBySupplierReq.get(`${supplierId}::${reqId}`) || null;

  const scenario: ScenarioSummary = useMemo(() => {
    const lines: ScenarioSummary["lines"] = [];
    let total: number | null = 0;
    let anyMissing = false;
    const supplierSet = new Set<string>();
    let worstLead: number | null = null;
    let exceptions = 0;
    let missing = 0;
    for (const req of requirements) {
      const supplierId = assignment[req.id] ?? recommendedSupplierId ?? null;
      const supplier = suppliers.find((s) => s.supplier_id === supplierId);
      if (!supplier) {
        lines.push({ part: req.part_number || req.item, supplier: "—", unitPrice: null, qty: req.quantity, currency: null, leadDays: null, missing: true });
        anyMissing = true; missing += 1; total = null;
        continue;
      }
      const line = priced(supplierId as string, req.id);
      supplierSet.add(supplierId as string);
      if (line && line.unit_price != null) {
        lines.push({
          part: req.part_number || req.item,
          supplier: supplier.supplier_name,
          unitPrice: line.unit_price,
          qty: line.quantity ?? req.quantity,
          currency: line.currency || supplier.currency,
          leadDays: parseLeadDays(line.lead_time),
          missing: false,
        });
        if (total != null) total += line.unit_price * (line.quantity ?? req.quantity);
        if (line.technical_status === "fail" || line.technical_status === "warning") exceptions += 1;
        const ld = parseLeadDays(line.lead_time);
        if (ld != null && (worstLead == null || ld > worstLead)) worstLead = ld;
      } else {
        lines.push({ part: req.part_number || req.item, supplier: supplier.supplier_name, unitPrice: null, qty: req.quantity, currency: supplier.currency, leadDays: null, missing: true });
        anyMissing = true; missing += 1; total = null; // never price missing lines as zero
      }
    }
    return {
      label: supplierSet.size > 1 ? `Split award — ${supplierSet.size} suppliers` : supplierSet.size === 1 ? `Single award — ${suppliers.find((s) => s.supplier_id === [...supplierSet][0])?.supplier_name}` : "No assignment",
      lines,
      total: anyMissing ? null : total,
      currency: suppliers[0]?.currency || null,
      suppliersUsed: supplierSet.size,
      worstLeadDays: worstLead,
      openExceptions: exceptions,
      missingLines: missing,
    };
  }, [assignment, requirements, suppliers, recommendedSupplierId, linesBySupplierReq]);

  // deterministic baseline: all lines to the recommended (or cheapest) supplier
  const baseline: ScenarioSummary | null = useMemo(() => {
    const base = recommendedSupplierId || rows.slice().sort((a, b) => (a.normalized_unit_cost ?? Infinity) - (b.normalized_unit_cost ?? Infinity))[0]?.supplier_id;
    if (!base) return null;
    const lines: ScenarioSummary["lines"] = [];
    let total: number | null = 0;
    let anyMissing = false;
    let worstLead: number | null = null;
    let exceptions = 0;
    let missing = 0;
    for (const req of requirements) {
      const supplier = rows.find((r) => r.supplier_id === base);
      const line = priced(base, req.id);
      if (line && line.unit_price != null) {
        lines.push({ part: req.part_number || req.item, supplier: supplier?.supplier_name || "", unitPrice: line.unit_price, qty: line.quantity ?? req.quantity, currency: line.currency || supplier?.currency || null, leadDays: parseLeadDays(line.lead_time), missing: false });
        if (total != null) total += line.unit_price * (line.quantity ?? req.quantity);
        if (line.technical_status === "fail" || line.technical_status === "warning") exceptions += 1;
        const ld = parseLeadDays(line.lead_time);
        if (ld != null && (worstLead == null || ld > worstLead)) worstLead = ld;
      } else {
        lines.push({ part: req.part_number || req.item, supplier: supplier?.supplier_name || "", unitPrice: null, qty: req.quantity, currency: supplier?.currency || null, leadDays: null, missing: true });
        anyMissing = true; missing += 1; total = null;
      }
    }
    return {
      label: `Single award — ${rows.find((r) => r.supplier_id === base)?.supplier_name || "recommended"}`,
      lines, total: anyMissing ? null : total,
      currency: rows[0]?.currency || null,
      suppliersUsed: 1, worstLeadDays: worstLead, openExceptions: exceptions, missingLines: missing,
    };
  }, [rows, recommendedSupplierId, requirements, linesBySupplierReq]);

  const savings = scenario.total != null && baseline?.total != null ? baseline.total - scenario.total : null;

  if (!rows.length || !requirements.length) {
    return (
      <div className="rounded-lg border border-dashed border-[var(--line-soft)] p-8 text-center text-sm ink-faint">
        Scenario analysis needs both extracted BOM lines and priced supplier quote lines.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-sm font-semibold tracking-tight">Award scenarios</div>
          <div className="label-caps ink-faint">ASSIGN LINES TO SUPPLIERS · TOTALS ARE DETERMINISTIC · NOTHING IS AWARDED HERE</div>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => setAssignment({})} className="rounded-md border border-[var(--line)] px-2.5 py-1.5 text-xs font-medium hover:border-[var(--foreground)]">Reset to recommendation</button>
          {onUseInDecision && scenario.total != null && (
            <button onClick={() => onUseInDecision(scenario)} className="rounded-md bg-[var(--foreground)] px-3 py-1.5 text-xs font-medium text-white hover:bg-[var(--terracotta-hover)]">Record in decision rationale</button>
          )}
        </div>
      </div>

      {/* Summary panel */}
      <div className="grid gap-3 rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] p-4 sm:grid-cols-2 lg:grid-cols-4">
        <ScenarioMetric label="Scenario total" value={scenario.total != null ? `${scenario.currency || ""} ${scenario.total.toLocaleString(undefined, { maximumFractionDigits: 0 })}` : "Incomplete"} sub={scenario.total == null ? `${scenario.missingLines} line(s) not priced` : "all lines priced"} />
        <ScenarioMetric label="Suppliers used" value={String(scenario.suppliersUsed)} sub={scenario.suppliersUsed > 1 ? "split award" : "single source"} />
        <ScenarioMetric label="Worst-case lead" value={scenario.worstLeadDays != null ? `${scenario.worstLeadDays} days` : "—"} sub="longest quoted line" />
        <ScenarioMetric
          label={savings == null ? "vs single-award" : savings >= 0 ? "Savings vs single" : "Premium vs single"}
          value={savings == null ? "—" : `${Math.abs(savings).toLocaleString(undefined, { maximumFractionDigits: 0 })}`}
          sub={savings == null ? "baseline incomplete" : savings >= 0 ? `baseline ${baseline!.total!.toLocaleString(undefined, { maximumFractionDigits: 0 })}` : `baseline ${baseline!.total!.toLocaleString(undefined, { maximumFractionDigits: 0 })}`}
          tone={savings == null ? "neutral" : savings >= 0 ? "ok" : "warn"}
        />
      </div>

      {/* Assignment matrix */}
      <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
        <table className="w-full table-fixed text-sm">
          <thead className="bg-[var(--paper-low)]">
            <tr>
              <th className="border-b border-[var(--line-soft)] px-3 py-2 text-left label-caps ink-faint">BOM LINE</th>
              {suppliers.map((s) => (
                <th key={s.supplier_id} className="border-b border-[var(--line-soft)] px-3 py-2 text-left label-caps ink-faint">
                  {s.supplier_name}
                  {s.supplier_id === recommendedSupplierId && <span className="ml-1.5 text-[var(--terracotta)]">●</span>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {requirements.map((req) => (
              <tr key={req.id} className="border-b border-[var(--line-soft)] last:border-0">
                <td className="px-3 py-2">
                  <div className="font-medium">{req.part_number || req.item}</div>
                  <div className="data-mono ink-faint">qty {req.quantity.toLocaleString()}</div>
                </td>
                {suppliers.map((s) => {
                  const line = priced(s.supplier_id, req.id);
                  const chosen = (assignment[req.id] ?? recommendedSupplierId ?? null) === s.supplier_id;
                  return (
                    <td key={s.supplier_id} className={`px-3 py-2 ${chosen ? "bg-[var(--accent-soft)]" : ""}`}>
                      {line ? (
                        <button
                          onClick={() => setAssignment((a) => ({ ...a, [req.id]: s.supplier_id }))}
                          className={`w-full rounded border px-2 py-1.5 text-left ${chosen ? "border-[var(--terracotta)]" : "border-[var(--line-soft)] hover:border-[var(--line)]"}`}
                        >
                          <div className="data-mono num text-xs font-semibold">{line.currency || ""} {line.unit_price?.toFixed(2)}</div>
                          <div className="data-mono ink-faint text-[11px]">
                            {line.technical_status === "pass" ? "compliant" : line.technical_status === "warning" ? "⚠ warning" : line.technical_status === "fail" ? "✗ deviation" : "no tech data"}
                            {line.lead_time ? ` · ${line.lead_time}` : ""}
                          </div>
                        </button>
                      ) : (
                        <div className="rounded border border-dashed border-[var(--line-soft)] px-2 py-1.5 text-center">
                          <span className="label-caps ink-faint">not quoted</span>
                        </div>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Baseline comparison */}
      {baseline && compareOpen !== false && (
        <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-low)] p-4">
          <div className="label-caps mb-2 ink-faint">BASELINE — {baseline.label.toUpperCase()}</div>
          <div className="grid gap-3 text-sm sm:grid-cols-4">
            <ScenarioMetric compact label="Total" value={baseline.total != null ? `${baseline.currency || ""} ${baseline.total.toLocaleString(undefined, { maximumFractionDigits: 0 })}` : "Incomplete"} />
            <ScenarioMetric compact label="Suppliers" value="1" />
            <ScenarioMetric compact label="Worst lead" value={baseline.worstLeadDays != null ? `${baseline.worstLeadDays} days` : "—"} />
            <ScenarioMetric compact label="Open flags" value={String(baseline.openExceptions)} tone={baseline.openExceptions ? "warn" : "ok"} />
          </div>
        </div>
      )}

      <div className="text-xs ink-faint">
        Scenarios are what-if tools only. The authoritative award happens through <span className="font-data">Recommendation → Approve</span> — scenarios never modify sourcing state.
        {scenario.openExceptions > 0 && <span className="ml-1 text-[var(--amber-ink)]">This scenario includes {scenario.openExceptions} line(s) with technical flags.</span>}
      </div>
    </div>
  );
}

function ScenarioMetric({ label, value, sub, tone = "neutral", compact = false }: {
  label: string; value: string; sub?: string; tone?: "neutral" | "ok" | "warn" | "fail"; compact?: boolean;
}) {
  const color = tone === "ok" ? "text-[var(--lime-ink)]" : tone === "warn" ? "text-[var(--amber-ink)]" : tone === "fail" ? "text-[var(--red-ink)]" : "text-[var(--foreground)]";
  return (
    <div>
      <div className={`label-caps ink-faint ${compact ? "mb-0.5" : "mb-1"}`}>{label}</div>
      <div className={`num font-semibold tracking-tight ${compact ? "text-sm" : "text-xl"} ${color}`}>{value}</div>
      {sub && !compact && <div className="mt-0.5 text-xs ink-faint">{sub}</div>}
    </div>
  );
}

function parseLeadDays(value: string | null): number | null {
  if (!value) return null;
  const m = String(value).match(/(\d+)/);
  return m ? parseInt(m[1], 10) : null;
}
