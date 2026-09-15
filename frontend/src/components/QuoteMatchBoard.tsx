"use client";

/**
 * QuoteMatchBoard — the BOM ↔ quote-line relationship interface.
 *
 * Left column: BOM requirement nodes. Right column: extracted supplier quote
 * lines. A subtle SVG connector layer links matched pairs; uncertain or
 * missing matches are visually distinct. Selecting a node highlights its
 * relationships and dims the rest. Suggested matches can be confirmed by the
 * buyer — extraction never silently forces a match.
 */

import { useMemo, useState } from "react";
import type { QuoteLine } from "@/types";
import { StateChip } from "./PartFlowPrimitives";
import { ConceptIcons } from "./EmmetIcons";

export interface BomNode {
  id: string;
  part_number: string | null;
  item: string;
  quantity: number;
  material?: string | null;
}

interface Props {
  requirements: BomNode[];
  lines: QuoteLine[];
  onConfirmMatch?: (lineId: string, requirementId: string) => void;
  onUnmatch?: (lineId: string) => void;
}

type Row = { bom: BomNode; lines: QuoteLine[]; unmatched: QuoteLine[] };

export function QuoteMatchBoard({ requirements, lines, onConfirmMatch, onUnmatch }: Props) {
  const [selected, setSelected] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<"all" | "unmatched" | "exceptions" | "review">("all");

  const passesFilter = (line: QuoteLine) => {
    if (filter === "unmatched" && line.requirement_id) return false;
    if (filter === "exceptions" && !(line.technical_status === "fail" || line.technical_status === "warning")) return false;
    if (filter === "review" && !(line.needs_review && !line.confirmed)) return false;
    if (query.trim()) {
      const q = query.toLowerCase();
      const hay = `${line.supplier_part_name || ""} ${line.source_snippet || ""} ${line.currency || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  };

  const rows: Row[] = useMemo(
    () =>
      requirements
        .map((bom) => ({
          bom,
          lines: lines.filter((l) => l.requirement_id === bom.id && passesFilter(l)),
          unmatched: [],
        }))
        // with an active filter, keep BOM rows that have visible lines or when no text query is narrowing
        .filter((r) => r.lines.length > 0 || (!query.trim() && filter === "all")),
    [requirements, lines, filter, query],
  );
  const orphanLines = useMemo(
    () => lines.filter((l) => (!l.requirement_id || !requirements.some((r) => r.id === l.requirement_id)) && passesFilter(l)),
    [lines, requirements, filter, query],
  );

  const selectedRequirementLines = selected ? lines.filter((l) => l.requirement_id === selected).map((l) => l.id) : [];
  const exceptionCount = lines.filter((l) => l.technical_status === "fail" || l.technical_status === "warning").length;
  const reviewCount = lines.filter((l) => l.needs_review && !l.confirmed).length;
  const unmatchedCount = lines.filter((l) => !l.requirement_id).length;

  return (
    <div className="border border-[var(--line-soft)] bg-[var(--paper-bright)]">
      {/* header + filter toolbar */}
      <div className="border-b border-[var(--line-soft)] px-4 py-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="label-caps ink-faint">BOM PARTS ↔ SUPPLIER QUOTE LINES</div>
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1.5 text-[var(--ink-faint)]"><LegendLine tone="ok" /> matched</span>
            <span className="flex items-center gap-1.5 text-[var(--ink-faint)]"><LegendLine tone="warn" /> possible</span>
            <span className="flex items-center gap-1.5 text-[var(--ink-faint)]"><LegendLine tone="neutral" /> unmatched</span>
          </div>
        </div>
        <div className="mt-2.5 flex flex-wrap items-center gap-2">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search lines or source text…"
            className="h-8 w-56 rounded-md border border-[var(--line-soft)] bg-[var(--paper-bright)] px-2.5 text-sm outline-none placeholder:text-[var(--ink-faint)] focus:border-[var(--foreground)]"
          />
          <div className="flex rounded-md border border-[var(--line-soft)] p-0.5">
            {([
              ["all", `All ${lines.length}`],
              ["unmatched", `Unmatched ${unmatchedCount}`],
              ["exceptions", `Exceptions ${exceptionCount}`],
              ["review", `Needs review ${reviewCount}`],
            ] as const).map(([key, label]) => (
              <button
                key={key}
                onClick={() => setFilter(key)}
                className={`rounded px-2.5 py-1 text-xs font-medium ${filter === key ? "bg-[var(--foreground)] text-white" : "ink-muted hover:text-[var(--foreground)]"}`}
              >
                {label}
              </button>
            ))}
          </div>
          {(filter !== "all" || query) && (
            <button onClick={() => { setFilter("all"); setQuery(""); }} className="text-xs ink-faint hover:text-[var(--foreground)]">Clear</button>
          )}
        </div>
      </div>

      <div className="relative grid md:grid-cols-[1fr_auto_1fr]">
        {/* BOM column */}
        <div className="border-b border-[var(--line-soft)] md:border-b-0 md:border-r">
          <div className="label-caps border-b border-[var(--line-soft)] bg-[var(--paper-low)] px-4 py-2 ink-faint">BOM PARTS · {requirements.length}</div>
          <div className="divide-y divide-[var(--line-soft)]">
            {rows.map(({ bom, lines: linked }) => {
              const isDim = selected !== null && selected !== bom.id && !selectedRequirementLines.length && !linked.some((l) => l.id === selected);
              const isSel = selected === bom.id;
              return (
                <button
                  key={bom.id}
                  onClick={() => setSelected(isSel ? null : bom.id)}
                  className={`flex w-full items-center gap-3 px-4 py-2.5 text-left ${isSel ? "bg-[var(--accent-soft)]" : isDim ? "opacity-40 hover:opacity-70" : "hover:bg-[var(--paper-low)]"}`}
                >
                  <NodeDot tone={linked.some((l) => l.match_status === "matched") ? "ok" : linked.length ? "warn" : "neutral"} selected={isSel} />
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm font-medium">
                      {bom.part_number || bom.item}
                      {bom.part_number && bom.item && bom.item !== bom.part_number && <span className="ml-2 truncate text-xs ink-faint">{bom.item}</span>}
                    </div>
                    <div className="data-mono ink-faint">
                      qty {bom.quantity.toLocaleString()}{bom.material ? ` · ${bom.material}` : ""}
                    </div>
                  </div>
                  <span className="data-mono text-xs ink-faint">{linked.length ? `${linked.length} linked` : "—"}</span>
                </button>
              );
            })}
            {!requirements.length && <div className="px-4 py-8 text-center text-sm ink-faint">No BOM parts extracted yet.</div>}
          </div>
        </div>

        {/* connector gutter — decorative; real edges are implied by pairing & selection */}
        <div className="relative hidden w-16 md:block" aria-hidden="true">
          <svg className="absolute inset-0 h-full w-full" preserveAspectRatio="none">
            {rows.map(({ bom, lines: linked }) =>
              linked.map((l) => {
                const dim = selected !== null && selected !== bom.id && l.id !== selected;
                const tone = l.match_status === "matched" ? "var(--lime-ink)" : l.match_status === "possible" ? "var(--amber)" : "var(--line)";
                return (
                  <path
                    key={l.id}
                    d={`M 0,40 C 26,40 38,40 64,40`}
                    stroke={tone}
                    strokeWidth={selected && (selected === bom.id || l.id === selected) ? 1.75 : 1}
                    strokeDasharray={l.match_status === "matched" ? undefined : "3 3"}
                    opacity={dim ? 0.15 : 0.55}
                    fill="none"
                  />
                );
              }),
            )}
          </svg>
        </div>

        {/* quote lines column */}
        <div>
          <div className="label-caps border-b border-[var(--line-soft)] bg-[var(--paper-low)] px-4 py-2 ink-faint">SUPPLIER QUOTE LINES · {lines.length}</div>
          <div className="divide-y divide-[var(--line-soft)]">
            {rows.flatMap(({ bom, lines: linked }) =>
              linked.map((line) => (
                <QuoteLineRow
                  key={line.id}
                  line={line}
                  bomHint={bom.part_number || bom.item}
                  dim={selected !== null && selected !== line.id && selected !== bom.id}
                  selected={selected === line.id || selected === bom.id}
                  onSelect={() => setSelected(selected === line.id ? null : line.id)}
                  onConfirm={onConfirmMatch}
                  onUnmatch={onUnmatch}
                />
              )),
            )}
            {orphanLines.map((line) => (
              <QuoteLineRow
                key={line.id}
                line={line}
                dim={selected !== null && selected !== line.id}
                selected={selected === line.id}
                onSelect={() => setSelected(selected === line.id ? null : line.id)}
                onConfirm={onConfirmMatch}
                onUnmatch={onUnmatch}
                orphanOptions={requirements}
                onAssign={(reqId) => onConfirmMatch?.(line.id, reqId)}
              />
            ))}
            {!lines.length && (
              <div className="px-4 py-8 text-center text-sm ink-faint">
                No supplier quote lines ingested yet — responses appear here as extractable objects.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function QuoteLineRow({
  line, bomHint, dim, selected, onSelect, onConfirm, onUnmatch, orphanOptions, onAssign,
}: {
  line: QuoteLine;
  bomHint?: string;
  dim: boolean;
  selected: boolean;
  onSelect: () => void;
  onConfirm?: (lineId: string, requirementId: string) => void;
  onUnmatch?: (lineId: string) => void;
  orphanOptions?: BomNode[];
  onAssign?: (requirementId: string) => void;
}) {
  const [assigning, setAssigning] = useState(false);
  const tone = line.match_status === "matched" ? "ok" : line.match_status === "possible" ? "warn" : "neutral";
  const needsReview = line.needs_review && !line.confirmed;
  return (
    <div className={`px-4 py-2.5 ${selected ? "bg-[var(--accent-soft)]" : dim ? "opacity-40 hover:opacity-70" : "hover:bg-[var(--paper-low)]"}`}>
      <div className="flex items-center gap-3">
        <NodeDot tone={tone} selected={selected} onClick={onSelect} />
        <div className="min-w-0 flex-1 cursor-pointer" onClick={onSelect}>
          <div className="truncate text-sm font-medium">{line.supplier_part_name || "Unlabelled line"}</div>
          <div className="data-mono ink-faint">
            {line.unit_price != null ? `${line.currency || ""} ${line.unit_price}` : "not provided"} · {line.match_status}{line.match_confidence ? ` ${line.match_confidence}%` : ""}{bomHint && line.match_status !== "matched" ? ` → suggests ${bomHint}` : ""}
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          {line.technical_status === "fail" && <span title="Technical deviation"><ConceptIcons.exception size={13} className="text-[var(--red-ink)]" /></span>}
          {line.technical_status === "warning" && <span title="Technical warning"><ConceptIcons.exception size={13} className="text-[var(--amber-ink)]" /></span>}
          {line.confirmed && <StateChip tone="ok">confirmed</StateChip>}
        </div>
      </div>

      {/* Evidence + actions reveal on selection */}
      {selected && (
        <div className="mt-2 space-y-2 border-l-2 border-[var(--line-soft)] pl-3">
          {line.source_snippet && (
            <div className="text-xs ink-muted">
              <span className="label-caps ink-faint">source</span> <span className="font-data">&ldquo;{line.source_snippet}&rdquo;</span>
              {line.extraction_confidence && <span className="data-mono ml-2 ink-faint">{line.extraction_confidence} confidence</span>}
            </div>
          )}
          <div className="flex flex-wrap gap-1.5">
            {needsReview && onConfirm && orphanOptions === undefined && (
              <button onClick={() => bomHint && undefined} className="label-caps border border-[var(--accent)]/40 px-2 py-1 text-[var(--accent)]" disabled>
                confirm extraction
              </button>
            )}
            {needsReview && line.unit_price != null && onUnmatch && (
              <button onClick={() => onUnmatch(line.id)} className="label-caps border border-[var(--line)] px-2 py-1 ink-muted hover:border-[var(--foreground)]">
                mark unmatched
              </button>
            )}
          </div>
          {/* Orphan assignment: buyer explicitly links an unmatched line to a BOM part */}
          {assigning !== false && orphanOptions && orphanOptions.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              <span className="label-caps ink-faint self-center">link to:</span>
              {orphanOptions.map((bom) => (
                <button
                  key={bom.id}
                  onClick={() => { onAssign?.(bom.id); setAssigning(false); }}
                  className="data-mono border border-[var(--line)] px-1.5 py-0.5 hover:border-[var(--accent)] hover:text-[var(--accent)]"
                >
                  {bom.part_number || bom.item}
                </button>
              ))}
            </div>
          )}
          {orphanOptions && orphanOptions.length > 0 && !assigning && (
            <button onClick={() => setAssigning(true)} className="label-caps border border-[var(--accent)]/40 px-2 py-1 text-[var(--accent)]">
              link to BOM part
            </button>
          )}
        </div>
      )}
    </div>
  );
}

function NodeDot({ tone, selected, onClick }: { tone: "ok" | "warn" | "neutral"; selected?: boolean; onClick?: () => void }) {
  const color = tone === "ok" ? "bg-[var(--lime-ink)]" : tone === "warn" ? "bg-[var(--amber)]" : "border border-[var(--line)] bg-[var(--paper-bright)]";
  return (
    <span
      onClick={onClick}
      className={`h-2.5 w-2.5 shrink-0 rounded-full ring-offset-1 ${color} ${selected ? "ring-2 ring-[var(--accent)] ring-offset-[var(--paper-bright)]" : ""}`}
    />
  );
}

function LegendLine({ tone }: { tone: "ok" | "warn" | "neutral" }) {
  const style = tone === "ok" ? "bg-[var(--lime-ink)]" : tone === "warn" ? "bg-[var(--amber)]" : "bg-[var(--line)]";
  return <span className={`inline-block h-px w-5 ${style}`} />;
}
