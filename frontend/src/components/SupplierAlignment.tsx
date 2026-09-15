"use client";

/**
 * SupplierAlignment — capability alignment view (NOVEL UX 10).
 *
 * Rows: distinct required capabilities distilled from the BOM (material,
 * process, certifications). Columns: selected suppliers. Cells show whether
 * the supplier's declared capabilities cover the requirement — "evident"
 * (declared match), "declared" (claimed but generic), or "?" unknown.
 * Never fabricates a pass/fail: the source is the supplier's own declared
 * capability list, and unknown stays unknown.
 */

import { useMemo } from "react";
import type { Requirement, Supplier } from "@/types";
import { ConceptIcons } from "./EmmetIcons";

interface CapabilityRow {
  key: string;
  label: string;
  kind: "material" | "process" | "certification";
}

export function SupplierAlignment({ requirements, suppliers }: { requirements: Requirement[]; suppliers: Supplier[] }) {
  const rows = useMemo<CapabilityRow[]>(() => {
    const map = new Map<string, CapabilityRow>();
    for (const req of requirements) {
      if (req.material) {
        const key = `material:${req.material.toLowerCase()}`;
        if (!map.has(key)) map.set(key, { key, label: req.material, kind: "material" });
      }
      if (req.process) {
        const key = `process:${req.process.toLowerCase()}`;
        if (!map.has(key)) map.set(key, { key, label: req.process, kind: "process" });
      }
      for (const cert of req.constraints?.certifications || []) {
        const key = `cert:${String(cert).toLowerCase()}`;
        if (!map.has(key)) map.set(key, { key, label: String(cert), kind: "certification" });
      }
    }
    return [...map.values()];
  }, [requirements]);

  const coverage = (supplier: Supplier, row: CapabilityRow): "evident" | "declared" | "unknown" => {
    const caps = [...(supplier.capabilities || []), ...(supplier.materials || [])].map((c) => String(c).toLowerCase());
    const hay = caps.join(" | ");
    const needle = row.label.toLowerCase();
    if (!hay) return "unknown";
    // exact or meaningful substring match on declared capabilities
    if (caps.some((c) => c.includes(needle) || needle.includes(c))) return "evident";
    // loose family match: same material family (e.g. "aluminium" vs "aluminium 6061-t6")
    const family = needle.split(/[\s\d-]+/)[0];
    if (family.length > 3 && hay.includes(family)) return "declared";
    return "unknown";
  };

  if (!suppliers.length || !rows.length) {
    return (
      <div className="rounded-lg border border-dashed border-[var(--line-soft)] p-8 text-center text-sm ink-faint">
        Capability alignment appears once BOM lines specify material/process and supplier candidates exist.
      </div>
    );
  }

  return (
    <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
      <div className="border-b border-[var(--line-soft)] px-4 py-2.5">
        <div className="text-sm font-semibold tracking-tight">Capability alignment</div>
        <div className="label-caps ink-faint">REQUIRED CAPABILITY × SUPPLIER DECLARED CAPABILITY · FROM BOM + SUPPLIER RECORDS ONLY</div>
      </div>
      <div>
        <table className="w-full table-fixed text-sm">
          <thead className="bg-[var(--paper-low)]">
            <tr>
              <th className="border-b border-[var(--line-soft)] px-3 py-2 text-left label-caps ink-faint">REQUIRED CAPABILITY</th>
              {suppliers.map((s) => (
                <th key={s.id} className="border-b border-[var(--line-soft)] px-3 py-2 text-left label-caps ink-faint">
                  <div className="flex items-center gap-1.5"><ConceptIcons.supplier size={12} /> {s.name}</div>
                  <div className="mt-0.5">{s.approved === true ? <span className="text-[var(--lime-ink)]">approved</span> : <span className="text-[var(--amber-ink)]">ai-suggested</span>}</div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.key} className="border-b border-[var(--line-soft)] last:border-0">
                <td className="px-3 py-2.5">
                  <div className="flex items-center gap-2">
                    {row.kind === "material" ? <ConceptIcons.bom size={13} className="ink-faint" /> : row.kind === "process" ? <ConceptIcons.review size={13} className="ink-faint" /> : <ConceptIcons.approval size={13} className="ink-faint" />}
                    <span className="font-medium">{row.label}</span>
                    <span className="label-caps ink-faint">{row.kind}</span>
                  </div>
                </td>
                {suppliers.map((s) => {
                  const state = coverage(s, row);
                  return (
                    <td key={s.id} className="px-3 py-2.5">
                      {state === "evident" ? (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-[var(--lime-ink)]">✓ declared match</span>
                      ) : state === "declared" ? (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-[var(--lime-ink)]/70">✓ family match</span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs ink-faint">? not declared</span>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="border-t border-[var(--line-soft)] bg-[var(--paper-low)] px-4 py-2">
        <div className="label-caps ink-faint">SOURCE: SUPPLIER-DECLARED CAPABILITIES & MATERIALS · "NOT DECLARED" ≠ "NOT CAPABLE" — VERIFY BEFORE AWARD</div>
      </div>
    </div>
  );
}
