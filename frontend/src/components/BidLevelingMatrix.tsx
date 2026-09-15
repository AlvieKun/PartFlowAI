"use client";
import { useState } from "react";
import { BidLevelingRow } from "@/types";
import { StateChip } from "./PartFlowPrimitives";
import { ConceptIcons } from "./EmmetIcons";

export function BidLevelingMatrix({ rows, baseCurrency = "USD", selectedSupplierId, onSelectSupplier, expandedDetail }: {
  rows: BidLevelingRow[];
  baseCurrency?: string;
  selectedSupplierId?: string | null;
  onSelectSupplier?: (supplierId: string) => void;
  /** Rendered under the selected row — the bid-leveling focus-mode inspector. */
  expandedDetail?: React.ReactNode;
}) {
  const [localSelected, setLocalSelected] = useState<string | null>(null);
  const selected = selectedSupplierId !== undefined ? selectedSupplierId : localSelected;
  const handleSelect = (sid: string) =>
    onSelectSupplier ? onSelectSupplier(sid) : setLocalSelected((cur) => (cur === sid ? null : sid));

  if (!rows.length) return <div className="border border-dashed border-[var(--line-soft)] p-8 text-center text-sm ink-faint">No quotes available for comparison.</div>;
  const money = (value: number | null | undefined, currency?: string | null) =>
    value == null ? "—" : `${currency || baseCurrency} ${value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  const rank = (value: number | null) => (value == null ? "" : `#${value}`);

  const best = (flag: boolean) => (flag ? "font-semibold text-[var(--foreground)]" : "");

  return (
    <div className="border border-[var(--line-soft)] bg-[var(--paper-bright)]">
      <table className="w-full table-fixed text-[13px]">
        <thead className="sticky top-[113px] z-10 bg-[var(--paper-low)]">
          <tr>
            {["SUPPLIER", "RANK", "NORMALIZED", "QUOTED", "FREIGHT", "MOQ", "LEAD", "TERMS", "TECH", "LINES"].map((heading) => (
              <th key={heading} className="border-b border-[var(--line-soft)] px-2.5 py-2 text-left label-caps ink-faint">{heading}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const isSelected = selected === row.supplier_id;
            return (
              <FragmentRow
                key={row.supplier_id}
                row={row}
                isSelected={isSelected}
                onSelect={handleSelect}
                money={money}
                rank={rank}
                best={best}
                baseCurrency={baseCurrency}
                detail={isSelected ? expandedDetail : null}
              />
            );
          })}
        </tbody>
      </table>
      <div className="border-t border-[var(--line-soft)] bg-[var(--paper-low)] px-3 py-2">
        <div className="label-caps ink-faint">
          NORMALIZED = LINES + AMORTIZED NRE/TOOLING/SETUP {rows.some((r) => r.freight != null) ? "+ QUOTED FREIGHT" : "× INCOTERM FACTOR (FREIGHT NOT QUOTED)"} · RANKING IS DETERMINISTIC (COST/LEAD/TECH/RISK)
        </div>
      </div>
    </div>
  );
}

function FragmentRow({ row, isSelected, onSelect, money, rank, best, baseCurrency, detail }: {
  row: BidLevelingRow;
  isSelected: boolean;
  onSelect: (sid: string) => void;
  money: (v: number | null | undefined, c?: string | null) => string;
  rank: (v: number | null) => string;
  best: (f: boolean) => string;
  baseCurrency: string;
  detail: React.ReactNode;
}) {
  return (
    <>
      <tr
        onClick={() => onSelect(row.supplier_id)}
        className={`cursor-pointer border-b border-[var(--line-soft)] hover:bg-[var(--paper-low)] ${isSelected ? "bg-[var(--accent-soft)]/60" : row.best_normalized ? "bg-[var(--paper-low)]/50" : ""}`}
      >
        <td className="px-2.5 py-2.5">
          <div className="truncate font-medium">{row.supplier_name}</div>
          <div className="data-mono truncate text-[11px] ink-faint">{row.supplier_location || "Location unknown"}</div>
          {row.supplier_approved ? (
            <span className="label-caps mt-1 inline-block border border-[var(--lime-ink)]/30 px-1 py-0.5 text-[10px] text-[var(--lime-ink)]">APPROVED</span>
          ) : (
            <span className="label-caps mt-1 inline-block border border-[var(--amber)]/40 px-1 py-0.5 text-[10px] text-[var(--amber-ink)]">AI SUGGESTED</span>
          )}
        </td>
        <td className="px-2.5 py-2.5">
          <div className="data-mono num font-semibold">{rank(row.rank)}</div>
          <div className="data-mono num text-[11px] ink-faint">{row.composite_score != null ? row.composite_score.toFixed(2) : "—"}</div>
        </td>
        <td className={`data-mono num px-2.5 py-2.5 ${best(row.best_normalized)}`}>
          {money(row.normalized_unit_cost, baseCurrency)}
          {row.normalized_cost_is_estimate && <div className="label-caps mt-0.5 text-[10px] text-[var(--amber-ink)]">EST</div>}
        </td>
        <td className={`data-mono num px-2.5 py-2.5 ${best(row.best_price)}`}>
          {money(row.unit_price, row.currency)}
          {row.applied_price_breaks?.length > 0 && <div className="label-caps mt-0.5 text-[10px] text-[var(--lime-ink)]">BREAK@{row.applied_price_breaks[0].qty}</div>}
        </td>
        <td className="data-mono num px-2.5 py-2.5">
          {row.freight != null ? money(row.freight, row.currency) : <span className="ink-faint">not qtd</span>}
        </td>
        <td className="data-mono num px-2.5 py-2.5">{row.moq?.toLocaleString() || "—"}</td>
        <td className="data-mono px-2.5 py-2.5">
          <span className={best(row.best_lead_time)}>{row.lead_time || "—"}</span>
          {row.lead_time_days != null && <div className="num text-[11px] ink-faint">{row.lead_time_days}d</div>}
        </td>
        <td className="data-mono px-2.5 py-2.5 text-[11px]">
          {row.incoterms || <span className="ink-faint">missing</span>}
          <div className="ink-faint">{row.payment_terms || "terms missing"}</div>
        </td>
        <td className="px-2.5 py-2.5">
          <StateChip tone={row.technical_status === "pass" ? "ok" : row.technical_status === "warning" ? "warn" : row.technical_status === "fail" ? "fail" : "neutral"}>
            {row.technical_status ? row.technical_status.replace("_", " ") : "no data"}
          </StateChip>
          {row.exceptions_open > 0 && <div className="label-caps mt-0.5 flex items-center gap-1 text-[10px] text-[var(--red-ink)]"><ConceptIcons.exception size={10} /> {row.exceptions_open}</div>}
        </td>
        <td className="data-mono num px-2.5 py-2.5">
          {row.completeness ? `${row.completeness.lines_quoted}/${row.completeness.lines_total}` : "—"}
          {row.completeness && !row.completeness.complete && <div className="label-caps text-[10px] text-[var(--red-ink)]">INCOMP</div>}
          {row.quote_expired && <div className="label-caps text-[10px] text-[var(--red-ink)]">EXPIRED</div>}
          {row.quote_validity_days != null && !row.quote_expired && row.quote_validity_days <= 7 && (
            <div className="label-caps text-[10px] text-[var(--amber-ink)]">EXP {row.quote_validity_days}D</div>
          )}
        </td>
      </tr>
      {/* Focus-mode inspector — expands in place under the selected supplier */}
      {isSelected && detail && (
        <tr className="border-b border-[var(--line-soft)]">
          <td colSpan={10} className="p-0">{detail}</td>
        </tr>
      )}
    </>
  );
}
