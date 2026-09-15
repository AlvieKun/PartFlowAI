"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { BidLevelingMatrix } from "@/components/BidLevelingMatrix";
import { CostComposition, PriceBreakChart, TradeoffCanvas } from "@/components/BidVisuals";
import { QuoteMatchBoard } from "@/components/QuoteMatchBoard";
import { ScenarioWorkspace } from "@/components/ScenarioWorkspace";
import { SupplierAlignment } from "@/components/SupplierAlignment";
import { DecisionTrail, ExceptionBranch, TraceabilityStrip, type TrailNode } from "@/components/VisualReview";
import { RecommendationCard } from "@/components/RecommendationCard";
import { PurchaseOrderView } from "@/components/PurchaseOrderView";
import { ObjectStat, ProvenanceTag, StateChip, WorkflowRail, SectionLabel, Button } from "@/components/PartFlowPrimitives";
import { ConceptIcons, CloudMarkOutline } from "@/components/EmmetIcons";
import {
  AuditEvent,
  BidLevelingMatrixData,
  FollowUpDraft,
  OutreachTracker,
  PriceBreakAnalysis,
  PurchaseOrder,
  Recommendation,
  SourcingRequestDetail,
  TechnicalException,
  TimelineEvent,
} from "@/types";

const LABELS: Record<string, string> = {
  draft: "Drafting", requirements_extracted: "Requirements extracted", suppliers_found: "Suppliers found",
  rfqs_sent: "RFQs dispatched", responses_received: "Responses received", quotes_normalized: "Quotes normalized",
  bids_leveled: "Bids leveled", recommendation_ready: "Decision ready", approved: "Approved",
  po_drafted: "PO drafted", completed: "Completed",
};

const TABS = [
  { key: "overview", label: "Overview", icon: "activity" },
  { key: "requirements", label: "Requirements", icon: "bom" },
  { key: "suppliers", label: "Suppliers", icon: "supplier" },
  { key: "quotes", label: "Quotes", icon: "quote" },
  { key: "review", label: "Review", icon: "review" },
  { key: "leveling", label: "Bid Leveling", icon: "scales" },
  { key: "scenarios", label: "Scenarios", icon: "award" },
  { key: "decision", label: "Decision", icon: "compass" },
  { key: "po", label: "PO & Exports", icon: "po" },
] as const;
type TabKey = (typeof TABS)[number]["key"];

export default function Workspace() {
  const { id } = useParams<{ id: string }>();
  const [tab, setTab] = useState<TabKey>(() => {
    const hash = typeof window !== "undefined" ? window.location.hash.replace("#", "") : "";
    return (TABS.some((t) => t.key === hash) ? hash : "overview") as TabKey;
  });
  const [sr, setSr] = useState<SourcingRequestDetail | null>(null);
  const [rfqs, setRfqs] = useState<any[]>([]);
  const [outreach, setOutreach] = useState<OutreachTracker | null>(null);
  const [bidLeveling, setBidLeveling] = useState<BidLevelingMatrixData | null>(null);
  const [priceBreaks, setPriceBreaks] = useState<PriceBreakAnalysis[]>([]);
  const [levelingMode, setLevelingMode] = useState<"standard" | "visual">("standard");
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<PurchaseOrder[]>([]);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [selectedRequirement, setSelectedRequirement] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [action, setAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [responding, setResponding] = useState<string | null>(null);
  const [responseText, setResponseText] = useState("");
  const [followUp, setFollowUp] = useState<FollowUpDraft | null>(null);
  const [expandedQuote, setExpandedQuote] = useState<string | null>(null);
  const [selectedSupplier, setSelectedSupplier] = useState<string | null>(null);

  useEffect(() => { window.history.replaceState(null, "", `#${tab}`); }, [tab]);

  const load = useCallback(async () => {
    setError(null);
    try {
      const request = await api.getRequest(id);
      setSr(request);
      setTimeline(parseTimeline(request.ai_timeline));
      setAudit(request.audit_events || []);
      const [nextRfqs, nextOutreach, nextRecs, nextPos] = await Promise.all([
        api.getRfqs(id), api.getOutreach(id).catch(() => null),
        api.getRecommendations(id), api.getPurchaseOrders(id),
      ]);
      setRfqs(nextRfqs);
      setOutreach(nextOutreach);
      setRecommendations(nextRecs);
      setPurchaseOrders(nextPos);
      const leveling = await api.getBidLeveling(id).catch(() => null);
      setBidLeveling(leveling);
      setPriceBreaks(leveling ? await api.getPriceBreaks(id).catch(() => []) : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load this sourcing operation.");
    } finally {
      setLoading(false);
    }
  }, [id]);
  useEffect(() => { load(); }, [load]);

  const run = async (name: string, task: () => Promise<unknown>) => {
    setAction(name); setError(null);
    try { await task(); await load(); }
    catch (err) { setError(err instanceof Error ? err.message : "The operation could not be completed."); }
    finally { setAction(null); }
  };
  const submitResponse = (rfqId: string) => run("response", async () => {
    await api.submitResponse(id, rfqId, { response_text: responseText });
    setResponding(null); setResponseText("");
  });
  const approve = (recId: string) => run("approve", async () => {
    await api.approveRecommendation(id, recId);
    await api.generatePo(id, recId);
  });
  const decideException = (exc: TechnicalException, decision: "approved" | "rejected" | "clarification_requested") =>
    run(`exc-${exc.id}`, () => api.decideException(id, exc.id, { decision, reviewer: "buyer" }));

  const openExceptions = useMemo(() => (sr?.exceptions || []).filter((e) => e.status === "awaiting_review"), [sr]);
  const hasQuotes = (bidLeveling?.rows?.length || 0) > 0;
  const allQuoteLines = useMemo(
    () => (bidLeveling?.rows || []).flatMap((r) => ((r as any).lines || [])) as Array<any>,
    [bidLeveling],
  );

  if (loading) return <ProcessingState />;
  if (!sr) return (
    <div className="flex min-h-full items-center justify-center">
      <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] p-10 text-center">
        <CloudMarkOutline size={26} className="mx-auto mb-3 text-[var(--line)]" />
        <div className="label-caps mb-2 ink-faint">REQUEST NOT FOUND</div>
        <p className="text-sm ink-muted">{error || "This sourcing request is unavailable."}</p>
        <Link href="/" className="mt-5 inline-block text-sm font-medium text-[var(--accent)] hover:underline">← Back to workspace</Link>
      </div>
    </div>
  );

  const requirementLineCount = (reqId: string) => allQuoteLines.filter((l) => l.requirement_id === reqId).length;

  const trailNodes: TrailNode[] = [
    { key: "intake", label: "Intake & extraction", icon: "requirement", done: sr.requirements.length > 0, detail: `${sr.requirements.length} parts`, audit: audit.filter((a) => /intake|extract|bom/i.test(a.event_type)) },
    { key: "drawings", label: "Drawing package matched", icon: "drawing", done: sr.attachments.length > 0, detail: sr.attachments.length ? `${sr.attachments.filter((a) => a.match_status === "matched").length}/${sr.attachments.length} matched` : undefined, audit: audit.filter((a) => /drawing|attach/i.test(a.event_type)) },
    { key: "suppliers", label: "Suppliers selected", icon: "supplier", done: sr.suppliers.length > 0, detail: sr.suppliers.length ? `${sr.suppliers.filter((s) => s.selected).length} of ${sr.suppliers.length}` : undefined, audit: audit.filter((a) => /supplier|discover/i.test(a.event_type)) },
    { key: "rfqs", label: "RFQs dispatched", icon: "rfq", done: rfqs.length > 0, detail: rfqs.length ? `${rfqs.length} sent` : undefined, audit: audit.filter((a) => /rfq/i.test(a.event_type)) },
    { key: "responses", label: "Responses received", icon: "evidence", done: allQuoteLines.length > 0, detail: allQuoteLines.length ? `${allQuoteLines.length} quote lines` : undefined, audit: audit.filter((a) => /response|quote/i.test(a.event_type)) },
    { key: "exceptions", label: "Technical review", icon: "exception", done: sr.exceptions.length > 0 ? sr.exceptions.every((e) => e.status !== "awaiting_review") : false, detail: sr.exceptions.length ? `${sr.exceptions.filter((e) => e.status === "awaiting_review").length} open` : sr.requirements.length ? "no deviations detected" : undefined, audit: audit.filter((a) => /exception/i.test(a.event_type)) },
    { key: "recommendation", label: "Recommendation", icon: "compass", done: recommendations.length > 0, audit: audit.filter((a) => /recommend/i.test(a.event_type)) },
    { key: "approval", label: "Human approval", icon: "approval", done: ["approved", "po_drafted", "completed"].includes(sr.status), audit: audit.filter((a) => /approv|award/i.test(a.event_type)) },
    { key: "po", label: "Purchase order drafted", icon: "po", done: purchaseOrders.length > 0, detail: purchaseOrders.length ? purchaseOrders[0].supplier_name : undefined, audit: audit.filter((a) => /po|purchase/i.test(a.event_type)) },
  ];

  return (
    <div className="min-h-full">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-[var(--line-soft)] bg-[var(--paper-bright)]/95 px-6 py-3 backdrop-blur md:px-8">
        <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Link href="/" className="text-sm ink-faint hover:text-[var(--foreground)]">← Workspace</Link>
            <span className="h-4 w-px bg-[var(--line-soft)]" />
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="data-mono text-[var(--accent)]">{outreach?.rfq_number || sr.rfq_number || id.slice(0, 8).toUpperCase()}</span>
                <h1 className="truncate text-sm font-semibold tracking-tight">{sr.title}</h1>
              </div>
              <div className="data-mono ink-faint">
                {sr.requirements.length} parts · {sr.suppliers.filter((s) => s.selected).length} suppliers · {allQuoteLines.length} quote lines · {sr.exceptions.length} exceptions
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {openExceptions.length > 0 && (
              <button onClick={() => setTab("review")} className="label-caps flex items-center gap-1.5 rounded-md border border-[var(--amber)]/40 bg-[var(--amber-soft)] px-2.5 py-1.5 text-[var(--amber-ink)] hover:border-[var(--amber)]">
                <ConceptIcons.exception size={12} /> {openExceptions.length} to review
              </button>
            )}
            <StateChip tone={statusTone(sr.status)}>{LABELS[sr.status] || sr.status}</StateChip>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-[1400px] px-6 py-5 md:px-8">
        <div className="mb-4"><WorkflowRail status={sr.status} /></div>

        {error && (
          <div role="alert" className="mb-5 flex items-center justify-between rounded-md border border-[var(--red)]/30 bg-[var(--red-soft)] px-4 py-2.5 text-sm text-[var(--red-ink)]">
            <span>{error}</span>
            <button onClick={() => setError(null)} aria-label="Dismiss error" className="ink-faint">×</button>
          </div>
        )}

        {/* Tabs — wrap instead of horizontal scroll */}
        <div className="mb-6 flex flex-wrap gap-1 border-b border-[var(--line-soft)]">
          {TABS.map((t) => {
            const Icon = ConceptIcons[t.icon];
            const active = tab === t.key;
            const badge = t.key === "review" && openExceptions.length > 0 ? openExceptions.length : null;
            return (
              <button
                key={t.key}
                onClick={() => setTab(t.key)}
                className={`-mb-px flex items-center gap-1.5 whitespace-nowrap border-b-2 px-3 py-2 text-sm ${
                  active ? "border-[var(--foreground)] font-medium text-[var(--foreground)]" : "border-transparent ink-muted hover:border-[var(--line)] hover:text-[var(--foreground)]"
                }`}
              >
                <Icon size={14} className={active ? "" : "ink-faint"} />
                {t.label}
                {badge != null && <span className="num ml-1 rounded-full bg-[var(--amber)]/15 px-1.5 text-xs text-[var(--amber-ink)]">{badge}</span>}
              </button>
            );
          })}
        </div>

        {/* ------------------------------------------------ OVERVIEW */}
        {tab === "overview" && (
          <div className="space-y-8">
            <div className="grid grid-cols-2 divide-[var(--line-soft)] rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] sm:grid-cols-3 md:grid-cols-6 md:divide-x">
              <ObjectStat icon="bom" label="BOM lines" value={sr.requirements.length} />
              <ObjectStat icon="drawing" label="Drawings" value={sr.attachments.length} />
              <ObjectStat icon="supplier" label="Suppliers" value={sr.suppliers.filter((s) => s.selected).length} />
              <ObjectStat icon="rfq" label="RFQs out" value={rfqs.length} />
              <ObjectStat icon="quote" label="Quote lines" value={allQuoteLines.length} />
              <ObjectStat icon="exception" label="Exceptions" value={openExceptions.length} tone={openExceptions.length ? "fail" : "ok"} />
            </div>

            {/* Commercial envelope */}
            <section>
              <div className="label-caps mb-3 ink-faint">COMMERCIAL ENVELOPE</div>
              <div className="grid gap-x-8 gap-y-3 rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] p-5 text-sm sm:grid-cols-3 md:grid-cols-4">
                <EnvField label="RFQ No." value={sr.rfq_number} />
                <EnvField label="Currency" value={sr.currency} />
                <EnvField label="Incoterms" value={sr.incoterms} />
                <EnvField label="Payment" value={sr.payment_terms} />
                <EnvField label="Buyer" value={sr.buyer} />
                <EnvField label="Required by" value={sr.required_date} />
                <EnvField label="Project" value={sr.project} />
                <EnvField label="Quote validity" value={sr.quote_validity_days ? `${sr.quote_validity_days} days` : null} />
              </div>
            </section>

            <section>
              <div className="label-caps mb-3 ink-faint">DECISION TRAIL</div>
              <DecisionTrail nodes={trailNodes} />
            </section>
          </div>
        )}

        {/* ------------------------------------------------ REQUIREMENTS */}
        {tab === "requirements" && (
          <div className="space-y-6">
            <section>
              <div className="mb-3 flex items-baseline justify-between">
                <div className="label-caps ink-faint">STRUCTURED BOM · {sr.requirements.length} LINES</div>
                <span className="data-mono ink-faint">{sr.requirements.some((r) => r.provenance === "user_confirmed") ? "partially buyer-confirmed" : "AI extracted"}</span>
              </div>
              <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
                <table className="w-full text-sm">
                  <thead className="bg-[var(--paper-low)]">
                    <tr>{["PART", "QTY", "MATERIAL", "PROCESS", "REV", "DRAWING", "PROVENANCE", ""].map((h) => (
                      <th key={h} className="border-b border-[var(--line-soft)] px-3 py-2 text-left label-caps ink-faint">{h}</th>
                    ))}</tr>
                  </thead>
                  <tbody>
                    {sr.requirements.map((req) => (
                      <tr
                        key={req.id}
                        onClick={() => setSelectedRequirement(selectedRequirement === req.id ? null : req.id)}
                        className={`cursor-pointer border-b border-[var(--line-soft)] last:border-0 hover:bg-[var(--paper-low)] ${selectedRequirement === req.id ? "bg-[var(--accent-soft)]" : ""}`}
                      >
                        <td className="px-3 py-2.5">
                          <div className="font-medium">{req.part_number || req.item}</div>
                          {req.part_number && req.item && req.item !== req.part_number && <div className="text-xs ink-faint">{req.item}</div>}
                        </td>
                        <td className="data-mono num px-3 py-2.5">{req.quantity.toLocaleString()}</td>
                        <td className="data-mono px-3 py-2.5 ink-muted">{req.material || <span className="ink-faint">—</span>}</td>
                        <td className="data-mono px-3 py-2.5 ink-muted">{req.process || <span className="ink-faint">—</span>}</td>
                        <td className="data-mono px-3 py-2.5">{req.revision || <span className="ink-faint">—</span>}</td>
                        <td className="data-mono px-3 py-2.5 ink-muted">{req.drawing_reference || <span className="ink-faint">—</span>}</td>
                        <td className="px-3 py-2.5"><ProvenanceTag kind={req.provenance === "user_confirmed" ? "human" : "ai"} /></td>
                        <td className="data-mono px-3 py-2.5 ink-faint">{requirementLineCount(req.id) ? `${requirementLineCount(req.id)} quoted` : ""}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {!sr.requirements.length && <EmptyInline message="No BOM lines were extracted from the source material." />}
              </div>
            </section>

            {/* Traceability for selected requirement */}
            {selectedRequirement && (() => {
              const req = sr.requirements.find((r) => r.id === selectedRequirement);
              if (!req) return null;
              return (
                <section>
                  <div className="label-caps mb-3 ink-faint">TRACEABILITY — {req.part_number || req.item}</div>
                  <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] p-4">
                    <TraceabilityStrip
                      requirement={req}
                      attachments={sr.attachments}
                      quoteLines={allQuoteLines.filter((l) => l.requirement_id === req.id)}
                    />
                  </div>
                </section>
              );
            })()}

            {/* Drawing package */}
            {sr.attachments.length > 0 && (
              <section>
                <div className="label-caps mb-3 ink-faint">DRAWING PACKAGE · FILE → BOM MATCHING</div>
                <div className="divide-y divide-[var(--line-soft)] rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
                  {sr.attachments.map((att) => (
                    <div key={att.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5">
                      <div className="flex items-center gap-2.5">
                        <ConceptIcons.drawing size={14} className="ink-faint" />
                        <span className="data-mono">{att.filename}</span>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-xs ink-faint">{att.match_reason}</span>
                        <StateChip tone={att.match_status === "matched" ? "ok" : att.match_status === "possible" ? "warn" : "fail"}>
                          {att.match_status === "matched" ? "matched" : att.match_status === "possible" ? "possible — review" : "missing drawing"}{att.match_confidence ? ` ${att.match_confidence}%` : ""}
                        </StateChip>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {/* ------------------------------------------------ SUPPLIERS */}
        {tab === "suppliers" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="label-caps ink-faint">SUPPLIER FIELD · {sr.suppliers.filter((s) => s.selected).length} OF {sr.suppliers.length} SELECTED</div>
              {sr.requirements.length > 0 && !sr.suppliers.length && (
                <button onClick={() => run("discover", () => api.discoverSuppliers(id))} disabled={action === "discover"} className="rounded-md bg-[var(--foreground)] px-3.5 py-2 text-sm font-medium text-white hover:bg-[var(--terracotta-hover)] disabled:opacity-40">
                  {action === "discover" ? "Discovering…" : "Discover suppliers"}
                </button>
              )}
            </div>
            <div className="rounded-md border border-[var(--amber)]/30 bg-[var(--amber-soft)] px-4 py-2.5 text-sm text-[var(--amber-ink)]">
              <ProvenanceTag kind="ai" /> <span className="ml-2">Candidates are generated from the BOM and are NOT verified — confirm capability before award.</span>
            </div>
            <SupplierAlignment requirements={sr.requirements} suppliers={sr.suppliers.filter((s) => s.selected)} />
            <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
              {sr.suppliers.map((supplier) => (
                <div key={supplier.id} className={`rounded-lg border bg-[var(--paper-bright)] p-4 ${!supplier.selected ? "opacity-55" : "border-[var(--line-soft)] hover:border-[var(--line)]"}`}>
                  <div className="mb-2 flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <ConceptIcons.supplier size={15} className="ink-faint" />
                      <div>
                        <div className="text-sm font-semibold">{supplier.name}</div>
                        <div className="data-mono ink-faint">{supplier.location || "Location unknown"}</div>
                      </div>
                    </div>
                    {supplier.approved === true ? <StateChip tone="ok">approved</StateChip> : <ProvenanceTag kind="demo" />}
                  </div>
                  <div className="text-sm ink-muted">{supplier.relevance || supplier.capabilities?.join(" · ") || "Capabilities not specified"}</div>
                  {supplier.contact_email && <div className="data-mono mt-1.5 ink-faint">{supplier.contact_email}</div>}
                  <div className="mt-3 flex gap-2">
                    <button onClick={() => run(`sel-${supplier.id}`, () => api.updateSupplier(id, supplier.id, { selected: !supplier.selected }))}
                      className="rounded-md border border-[var(--line)] px-2.5 py-1.5 text-xs font-medium hover:border-[var(--foreground)]">
                      {supplier.selected ? "Remove from RFQ" : "Select for RFQ"}
                    </button>
                    {supplier.approved !== true && (
                      <button onClick={() => run(`apr-${supplier.id}`, () => api.updateSupplier(id, supplier.id, { approved: true }))}
                        className="rounded-md border border-[var(--line)] px-2.5 py-1.5 text-xs font-medium hover:border-[var(--lime-ink)] hover:text-[var(--lime-ink)]">
                        Mark approved
                      </button>
                    )}
                  </div>
                </div>
              ))}
              {!sr.suppliers.length && <div className="md:col-span-2 lg:col-span-3"><EmptyInline message="No candidates yet — discover suppliers once BOM lines are available." /></div>}
            </div>
          </div>
        )}

        {/* ------------------------------------------------ QUOTES */}
        {tab === "quotes" && (
          <div className="space-y-8">
            {/* Outreach */}
            <section>
              <div className="mb-3 flex items-center justify-between">
                <div className="label-caps ink-faint">SUPPLIER OUTREACH</div>
                {sr.suppliers.some((s) => s.selected) && !rfqs.length && (
                  <button onClick={() => run("rfqs", () => api.generateRfqs(id))} disabled={action === "rfqs"}
                    className="rounded-md bg-[var(--foreground)] px-3.5 py-2 text-sm font-medium text-white hover:bg-[var(--terracotta-hover)] disabled:opacity-40">
                    {action === "rfqs" ? "Dispatching…" : "Dispatch RFQs (simulated)"}
                  </button>
                )}
              </div>
              <div className="mb-3 flex items-center gap-2 rounded-md border border-[var(--line-soft)] bg-[var(--paper-low)] px-4 py-2.5 text-sm ink-muted">
                <ProvenanceTag kind="simulated" />
                <span>RFQs are prepared for review — no real email is sent. Sourcing inbox (demo): <span className="data-mono">{outreach?.inbox_address || `rfq-${id.slice(0, 8)}@emmet.example`}</span></span>
              </div>
              {outreach && outreach.rows.length > 0 ? (
                <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
                  <table className="w-full text-sm">
                    <thead className="bg-[var(--paper-low)]">
                      <tr>{["SUPPLIER", "STATUS", "DUE", "LINES QUOTED", "FOLLOW-UPS", ""].map((h) => (
                        <th key={h} className="border-b border-[var(--line-soft)] px-3 py-2 text-left label-caps ink-faint">{h}</th>
                      ))}</tr>
                    </thead>
                    <tbody>
                      {outreach.rows.map((row) => (
                        <tr key={row.rfq_id} className="border-b border-[var(--line-soft)] last:border-0">
                          <td className="px-3 py-2.5">
                            <div className="font-medium">{row.supplier_name}</div>
                            <div className="data-mono ink-faint">{row.supplier_location}</div>
                          </td>
                          <td className="px-3 py-2.5">
                            <StateChip tone={row.status === "responded" ? "ok" : row.status === "overdue" ? "fail" : row.status === "sent" ? "info" : "neutral"}>
                              {row.status.replace("_", " ")}
                            </StateChip>
                            {row.exceptions_open > 0 && <div className="label-caps mt-1 text-[var(--amber-ink)]">{row.exceptions_open} exceptions</div>}
                          </td>
                          <td className="data-mono num px-3 py-2.5">
                            {row.response_due_date ? new Date(row.response_due_date).toLocaleDateString() : "—"}
                            {row.days_overdue > 0 && <div className="text-xs text-[var(--red-ink)]">overdue {row.days_overdue}d</div>}
                          </td>
                          <td className="data-mono num px-3 py-2.5">{row.quoted_lines} / {row.quoted_lines + row.missing_lines}</td>
                          <td className="data-mono num px-3 py-2.5">{row.follow_up_count}</td>
                          <td className="px-3 py-2.5">
                            <div className="flex flex-wrap gap-2">
                              {row.status !== "responded" && (
                                <button onClick={() => run(`fu-${row.rfq_id}`, async () => { setFollowUp(await api.draftFollowUp(id, row.rfq_id)); })}
                                  className="rounded-md border border-[var(--line)] px-2.5 py-1.5 text-xs font-medium hover:border-[var(--foreground)]">
                                  Draft follow-up
                                </button>
                              )}
                              <button onClick={() => setResponding(responding === row.rfq_id ? null : row.rfq_id)}
                                className="rounded-md border border-[var(--accent)]/40 px-2.5 py-1.5 text-xs font-medium text-[var(--accent)] hover:bg-[var(--accent-soft)]">
                                {responding === row.rfq_id ? "Cancel" : "+ Response"}
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <EmptyInline message={rfqs.length ? "No outreach data available." : "Dispatch RFQs to selected suppliers to begin outreach."} />
              )}

              {followUp && (
                <div className="mt-3 rounded-lg border border-[var(--line-soft)] bg-[var(--paper-low)] p-4">
                  <div className="mb-2 flex items-center justify-between">
                    <div className="label-caps ink-muted">DRAFT FOLLOW-UP — {followUp.supplier_name.toUpperCase()} · REVIEW BEFORE SENDING</div>
                    <button onClick={() => setFollowUp(null)} className="ink-faint" aria-label="Close follow-up draft">×</button>
                  </div>
                  {followUp.days_overdue > 0 && <div className="data-mono mb-2 text-[var(--red-ink)]">Overdue by {followUp.days_overdue} day{followUp.days_overdue > 1 ? "s" : ""}</div>}
                  <div className="data-mono mb-2">{followUp.subject}</div>
                  <pre className="whitespace-pre-wrap border-t border-[var(--line-soft)] pt-3 text-sm ink-muted">{followUp.body}</pre>
                </div>
              )}

              {outreach?.rows.map((row) => responding === row.rfq_id ? (
                <div key={`resp-${row.rfq_id}`} className="mt-3 rounded-lg border border-[var(--accent)]/40 bg-[var(--paper-bright)] p-4">
                  <div className="label-caps mb-3 text-[var(--accent)]">INGEST RESPONSE — {row.supplier_name.toUpperCase()} · PASTE EMAIL / QUOTE TEXT</div>
                  <textarea value={responseText} onChange={(e) => setResponseText(e.target.value)} rows={7}
                    placeholder="Paste the supplier's quote here — email body, PDF text, or CSV rows…"
                    className="w-full resize-none rounded-md border border-[var(--line)] bg-[var(--paper)] p-3 font-data text-sm outline-none focus:border-[var(--accent)]" />
                  <div className="mt-3 flex gap-2">
                    <button disabled={!responseText.trim() || action === "response"} onClick={() => submitResponse(row.rfq_id)}
                      className="rounded-md bg-[var(--foreground)] px-3.5 py-2 text-sm font-medium text-white hover:bg-[var(--terracotta-hover)] disabled:opacity-40">
                      {action === "response" ? "Extracting…" : "Ingest & extract quote"}
                    </button>
                    <button onClick={() => { setResponding(null); setResponseText(""); }} className="rounded-md px-3 py-2 text-sm ink-muted">Cancel</button>
                  </div>
                </div>
              ) : null)}
            </section>

            {/* Quote matching — the relationship interface */}
            {allQuoteLines.length > 0 && (
              <section>
                <div className="mb-3 flex items-baseline justify-between">
                  <div className="label-caps ink-faint">QUOTE MATCHING — BOM ↔ SUPPLIER LINES</div>
                  <span className="data-mono ink-faint">select a node to inspect evidence</span>
                </div>
                <QuoteMatchBoard
                  requirements={sr.requirements.map((r) => ({ id: r.id, part_number: r.part_number, item: r.item, quantity: r.quantity, material: r.material }))}
                  lines={allQuoteLines as any}
                  onConfirmMatch={(lineId, requirementId) => run(`line-${lineId}`, () => api.confirmQuoteLine(id, lineId, { requirement_id: requirementId, match_status: "matched" }))}
                  onUnmatch={(lineId) => run(`line-${lineId}`, () => api.confirmQuoteLine(id, lineId, { match_status: "unmatched" }))}
                />
              </section>
            )}

            {/* Quote audit cards */}
            {hasQuotes && (
              <section>
                <div className="label-caps mb-3 ink-faint">EXTRACTED QUOTES — SOURCE & CONFIDENCE</div>
                <div className="space-y-3">
                  {bidLeveling!.rows.map((row) => (
                    <QuoteCard
                      key={row.supplier_id} row={row}
                      expanded={expandedQuote === row.supplier_id}
                      onToggle={() => setExpandedQuote(expandedQuote === row.supplier_id ? null : row.supplier_id)}
                      onConfirmLine={(lineId, data) => run(`line-${lineId}`, () => api.confirmQuoteLine(id, lineId, data))}
                    />
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {/* ------------------------------------------------ REVIEW */}
        {tab === "review" && (
          <div className="space-y-4">
            <SectionLabel>ENGINEERING REVIEW · {openExceptions.length} OPEN / {sr.exceptions.length} TOTAL</SectionLabel>
            {sr.exceptions.length ? (
              sr.exceptions.map((exc) => (
                <ExceptionBranch key={exc.id} exc={exc} busy={action === `exc-${exc.id}`} onDecide={(d) => decideException(exc, d)} />
              ))
            ) : (
              <div className="rounded-lg border border-dashed border-[var(--line-soft)] px-6 py-12 text-center">
                <ConceptIcons.approval size={22} className="mx-auto mb-3 text-[var(--lime-ink)]" />
                <div className="text-sm font-medium">All reviewed requirements are currently compliant.</div>
                <div className="mt-1 text-sm ink-faint">Deviations appear here when a supplier's offer differs from the engineering requirement.</div>
              </div>
            )}
          </div>
        )}

        {/* ------------------------------------------------ BID LEVELING */}
        {tab === "leveling" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="label-caps ink-faint">SUPPLIER COMPARISON — SELECT A ROW TO INSPECT ITS QUOTE IN DETAIL</div>
              <div className="flex rounded-md border border-[var(--line-soft)] p-0.5">
                {(["standard", "visual"] as const).map((mode) => (
                  <button key={mode} onClick={() => setLevelingMode(mode)}
                    className={`rounded px-3 py-1 text-xs font-medium capitalize ${levelingMode === mode ? "bg-[var(--foreground)] text-white" : "ink-muted hover:text-[var(--foreground)]"}`}>
                    {mode}
                  </button>
                ))}
              </div>
            </div>
            {hasQuotes ? (
              levelingMode === "standard" ? (
                <BidLevelingMatrix
                  rows={bidLeveling!.rows}
                  selectedSupplierId={selectedSupplier}
                  onSelectSupplier={(sid) => setSelectedSupplier(selectedSupplier === sid ? null : sid)}
                  expandedDetail={selectedSupplier ? (
                    <LevelingFocusPanel
                      row={bidLeveling!.rows.find((r) => r.supplier_id === selectedSupplier)!}
                      priceBreaks={priceBreaks.filter((p) => (p as any).supplier_id === selectedSupplier)}
                    />
                  ) : null}
                />
              ) : (
                <div className="space-y-6">
                  <TradeoffCanvas rows={bidLeveling!.rows} />
                  <CostComposition rows={bidLeveling!.rows} />
                  <PriceBreakChart analyses={priceBreaks} />
                </div>
              )
            ) : (
              <EmptyInline message="Supplier quotes appear here for comparison after responses are ingested." />
            )}
          </div>
        )}

        {/* ------------------------------------------------ SCENARIOS */}
        {tab === "scenarios" && (
          <div className="space-y-4">
            <div className="label-caps ink-faint">AWARD SCENARIOS — SPLIT-AWARD WHAT-IF</div>
            {hasQuotes ? (
              <ScenarioWorkspace
                requirements={sr.requirements.map((r) => ({ id: r.id, part_number: r.part_number, item: r.item, quantity: r.quantity }))}
                rows={bidLeveling!.rows}
                recommendedSupplierId={recommendations[0]?.supplier_id ?? null}
              />
            ) : (
              <EmptyInline message="Scenario analysis becomes available once priced quote lines exist." />
            )}
          </div>
        )}

        {/* ------------------------------------------------ DECISION */}
        {tab === "decision" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="label-caps ink-faint">RECOMMENDATION & APPROVAL</div>
              {hasQuotes && !recommendations.length && (
                <button onClick={() => run("recommend", () => api.createRecommendation(id))} disabled={action === "recommend"}
                  className="rounded-md bg-[var(--foreground)] px-3.5 py-2 text-sm font-medium text-white hover:bg-[var(--terracotta-hover)] disabled:opacity-40">
                  {action === "recommend" ? "Calculating…" : "Generate recommendation"}
                </button>
              )}
            </div>
            {recommendations.length ? (
              recommendations.map((rec) => (
                <RecommendationCard key={rec.id} recommendation={rec}
                  onApprove={rec.status === "approved" ? undefined : () => approve(rec.id)} approving={action === "approve"} />
              ))
            ) : (
              <EmptyInline message="A recommendation is generated after quotes are leveled. Ranking is deterministic; the AI explains it." />
            )}
          </div>
        )}

        {/* ------------------------------------------------ PO & EXPORTS */}
        {tab === "po" && (
          <div className="space-y-6">
            <section>
              <div className="label-caps mb-3 ink-faint">DRAFT PURCHASE ORDER</div>
              {purchaseOrders.length ? (
                purchaseOrders.map((po) => <PurchaseOrderView key={po.id} po={po} srId={id} />)
              ) : (
                <EmptyInline message="The draft PO is created only after explicit recommendation approval." />
              )}
            </section>
            <section>
              <div className="label-caps mb-3 ink-faint">EXPORTS & CONNECTIONS</div>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] p-4">
                  <div className="label-caps mb-3 ink-faint">EXCEL EXPORTS</div>
                  <div className="flex flex-wrap gap-2">
                    <a href={api.exportBidLevelingUrl(id)} className="rounded-md border border-[var(--line)] px-3 py-2 text-xs font-medium hover:border-[var(--foreground)]">↓ Bid leveling CSV</a>
                    <a href={api.exportNormalizedQuotesUrl(id)} className="rounded-md border border-[var(--line)] px-3 py-2 text-xs font-medium hover:border-[var(--foreground)]">↓ Normalized quotes CSV</a>
                    {sr.awards.length > 0 && (
                      <a href={api.exportAwardUrl(id)} className="rounded-md border border-[var(--line)] px-3 py-2 text-xs font-medium hover:border-[var(--foreground)]">↓ Award comparison CSV</a>
                    )}
                  </div>
                  <div className="mt-2 text-xs ink-faint">Emmet remains the source of truth — exports are snapshots for Excel review.</div>
                </div>
                <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] p-4">
                  <div className="label-caps mb-3 ink-faint">CALENDAR & NOTIFICATIONS</div>
                  <div className="flex flex-wrap gap-2">
                    <a href={api.calendarIcsUrl(id)} className="rounded-md border border-[var(--line)] px-3 py-2 text-xs font-medium hover:border-[var(--foreground)]">↑ Deadlines to calendar (.ics)</a>
                    <a href={api.notifyPayloadUrl(id, "response", "slack")} target="_blank" rel="noreferrer" className="rounded-md border border-[var(--line)] px-3 py-2 text-xs font-medium hover:border-[var(--foreground)]">⧉ Slack payload (JSON)</a>
                    <a href={api.notifyPayloadUrl(id, "exception", "teams")} target="_blank" rel="noreferrer" className="rounded-md border border-[var(--line)] px-3 py-2 text-xs font-medium hover:border-[var(--foreground)]">⧉ Teams payload (JSON)</a>
                  </div>
                  <div className="mt-2 text-xs ink-faint">Slack/Teams bots and two-way calendar sync are not configured — payloads are for webhook/copy use. Emmet never posts or sends autonomously.</div>
                </div>
              </div>
            </section>
          </div>
        )}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Bid leveling focus mode — inspector panel for the selected supplier */
/* ------------------------------------------------------------------ */

function LevelingFocusPanel({ row, priceBreaks }: {
  row: BidLevelingMatrixData["rows"][number];
  priceBreaks: PriceBreakAnalysis[];
}) {
  const money = (v: number | null | undefined, currency?: string | null) =>
    v == null ? null : `${currency || row.currency || ""} ${v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  // Cost decomposition: show exactly how the normalized number was built.
  const unit = row.unit_price ?? 0;
  const nreU = row.nre ?? 0, toolU = row.tooling ?? 0, setupU = row.setup_fee ?? 0;
  const freight = row.freight;
  const hasFees = !!(row.nre || row.tooling || row.setup_fee || row.freight);
  const lines = (row as any).lines as Array<any> | undefined;
  return (
    <div className="border border-[var(--line-soft)] border-t-0 bg-[var(--paper-low)]">
      <div className="grid gap-x-8 gap-y-5 p-4 lg:grid-cols-3">
        {/* Cost decomposition */}
        <div>
          <div className="label-caps mb-2 ink-faint">NORMALIZED COST — HOW IT WAS CALCULATED</div>
          <div className="data-mono space-y-1.5 text-[13px]">
            <div className="flex justify-between"><span className="ink-muted">Unit price (quoted)</span><span className="num">{money(row.unit_price, row.currency) ?? "not provided"}</span></div>
            {hasFees && (
              <>
                {row.tooling != null && <div className="flex justify-between"><span className="ink-muted">Tooling</span><span className="num">{money(row.tooling, row.currency)}</span></div>}
                {row.nre != null && <div className="flex justify-between"><span className="ink-muted">NRE</span><span className="num">{money(row.nre, row.currency)}</span></div>}
                {row.setup_fee != null && <div className="flex justify-between"><span className="ink-muted">Setup</span><span className="num">{money(row.setup_fee, row.currency)}</span></div>}
                {freight != null && <div className="flex justify-between"><span className="ink-muted">Freight (quoted)</span><span className="num">{money(freight, row.currency)}</span></div>}
              </>
            )}
            <div className="flex justify-between border-t border-[var(--line)] pt-1.5 font-semibold"><span>Normalized unit</span><span className="num terracotta">{money(row.normalized_unit_cost, base(row)) ?? "estimate"}</span></div>
            {row.normalized_cost_is_estimate && <div className="label-caps text-[var(--amber-ink)]">estimate — freight not quoted, incoterm factor applied</div>}
            {row.fx_is_demo && row.fx_rate != null && row.fx_rate !== 1 && <div className="text-xs ink-faint">fx {row.fx_rate} (demo rate)</div>}
          </div>
        </div>
        {/* Commercial terms */}
        <div>
          <div className="label-caps mb-2 ink-faint">COMMERCIAL TERMS</div>
          <div className="data-mono space-y-1.5 text-[13px]">
            <div className="flex justify-between"><span className="ink-muted">MOQ</span><span className="num">{row.moq?.toLocaleString() ?? "not quoted"}</span></div>
            <div className="flex justify-between"><span className="ink-muted">Lead time</span><span>{row.lead_time ?? "—"}{row.lead_time_days != null ? ` (${row.lead_time_days}d)` : ""}</span></div>
            <div className="flex justify-between"><span className="ink-muted">Incoterms</span><span>{row.incoterms ?? "missing"}</span></div>
            <div className="flex justify-between"><span className="ink-muted">Payment</span><span>{row.payment_terms ?? "missing"}</span></div>
            <div className="flex justify-between"><span className="ink-muted">Validity</span><span>{row.quote_expired ? <span className="text-[var(--red-ink)]">EXPIRED</span> : row.quote_validity_days != null ? `${row.quote_validity_days} days` : "not stated"}</span></div>
            <div className="flex justify-between"><span className="ink-muted">Lines quoted</span><span className="num">{row.lines_quoted}/{row.lines_quoted + row.lines_missing}{row.lines_missing > 0 ? <span className="text-[var(--red-ink)]"> · {row.lines_missing} missing</span> : ""}</span></div>
          </div>
          {row.warnings?.length > 0 && (
            <div className="mt-2.5 space-y-1">
              {row.warnings.map((w: string, i: number) => <div key={i} className="flex gap-1.5 text-xs text-[var(--amber-ink)]"><span>!</span><span>{w}</span></div>)}
            </div>
          )}
        </div>
        {/* Price breaks */}
        <div>
          <div className="label-caps mb-2 ink-faint">PRICE BREAKS</div>
          {(() => {
            const pb = priceBreaks.length ? priceBreaks : (row.applied_price_breaks || []).map((b: any) => ({ qty: b.qty, unit_price: b.unit_price })) as any;
            if (!pb.length) return <div className="data-mono text-[13px] ink-faint">No quantity price breaks quoted.</div>;
            return (
              <div className="space-y-1">
                {pb.slice(0, 6).map((p: any, i: number) => (
                  <div key={i} className="data-mono flex items-center justify-between text-[13px]">
                    <span className="num ink-muted">{p.qty?.toLocaleString()}+ units</span>
                    <span className="num">{money(p.unit_price, row.currency) ?? "—"}</span>
                  </div>
                ))}
              </div>
            );
          })()}
        </div>
      </div>
      {/* Quote lines with evidence */}
      {lines && lines.length > 0 && (
        <div className="border-t border-[var(--line-soft)] p-4">
          <div className="label-caps mb-2 ink-faint">QUOTED LINES — SOURCE EVIDENCE</div>
          <div className="grid gap-2 md:grid-cols-2">
            {lines.slice(0, 8).map((line) => (
              <div key={line.id} className="rounded-md border border-[var(--line-soft)] bg-[var(--paper-bright)] p-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="truncate text-[13px] font-medium">{line.supplier_part_name || "Line"}</div>
                    <div className="data-mono text-[11px] ink-faint">
                      {line.match_status}{line.match_confidence ? ` ${line.match_confidence}%` : ""}{line.technical_status ? ` · tech ${line.technical_status}` : ""}
                    </div>
                  </div>
                  <div className="data-mono num text-[13px]">{line.unit_price != null ? money(line.unit_price, line.currency || row.currency) : <span className="ink-faint">not provided</span>}</div>
                </div>
                {line.deviations?.length > 0 && (
                  <div className="mt-1.5 space-y-0.5">
                    {line.deviations.map((d: any, i: number) => (
                      <div key={i} className="data-mono text-[11px]">
                        <span className="diff-req">- {d.field}: {d.required}</span>{" "}
                        <span className={`diff-off ${d.severity !== "fail" ? "diff-off-warn" : ""}`}>+ {d.quoted ?? "not provided"}</span>
                      </div>
                    ))}
                  </div>
                )}
                {line.source_snippet && (
                  <div className="mt-1.5 border-l-2 border-[var(--accent)]/40 pl-2 text-[11px] ink-muted">
                    <span className="font-data">&ldquo;{line.source_snippet}&rdquo;</span>
                  </div>
                )}
              </div>
            ))}
          </div>
          {lines.length > 8 && <div className="label-caps mt-2 ink-faint">+ {lines.length - 8} more lines — inspect on the Quotes tab</div>}
        </div>
      )}
    </div>
  );
}

function base(row: { currency: string | null }): string | null { return row.currency; }

/* ------------------------------------------------------------------ */
/* Shared pieces                                                       */
/* ------------------------------------------------------------------ */

function QuoteCard({ row, expanded, onToggle, onConfirmLine }: {
  row: BidLevelingMatrixData["rows"][number];
  expanded: boolean;
  onToggle: () => void;
  onConfirmLine: (lineId: string, data: { unit_price?: number; match_status?: string }) => void;
}) {
  return (
    <div className="rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)]">
      <button onClick={onToggle} className="flex w-full flex-wrap items-center justify-between gap-3 p-4 text-left">
        <div>
          <div className="flex items-center gap-2 text-sm font-semibold">
            <ConceptIcons.quote size={14} className="ink-faint" />
            {row.supplier_name}
            <span className="data-mono font-normal ink-faint">{row.currency} · {row.incoterms || "incoterms n/a"} · {row.payment_terms || "payment n/a"}</span>
          </div>
          <div className="data-mono mt-1 ink-faint">
            {row.lines_quoted}/{row.lines_quoted + row.lines_missing} lines quoted
            {row.lines_missing > 0 && <span className="text-[var(--red-ink)]"> · {row.lines_missing} missing</span>}
            {row.quote_expired && <span className="text-[var(--red-ink)]"> · EXPIRED</span>}
            {row.quote_validity_days !== null && row.quote_validity_days >= 0 && row.quote_validity_days <= 7 && <span className="text-[var(--amber-ink)]"> · expires in {row.quote_validity_days}d</span>}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {row.best_normalized && <StateChip tone="info">best normalized</StateChip>}
          <span className="label-caps ink-faint">{expanded ? "Hide lines" : "Inspect lines"}</span>
        </div>
      </button>
      {expanded && (
        <div className="border-t border-[var(--line-soft)] p-4">
          <div className="space-y-2.5">
            {(row as any).lines?.length ? (row as any).lines.map((line: any) => (
              <div key={line.id} className="rounded-md border border-[var(--line-soft)] bg-[var(--paper-low)] p-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-medium">{line.supplier_part_name}</div>
                    <div className="data-mono mt-0.5 ink-faint">
                      {line.match_status.toUpperCase()}{line.match_confidence ? ` ${line.match_confidence}%` : ""} · {line.match_method || "—"}
                      {line.technical_status && ` · tech ${line.technical_status.toUpperCase()}`}
                    </div>
                  </div>
                  <div className="data-mono num">{line.unit_price !== null ? `${line.currency || ""} ${line.unit_price}` : <span className="ink-faint">not provided</span>}</div>
                </div>
                {line.source_snippet && (
                  <div className="mt-2 border-l-2 border-[var(--accent)]/40 pl-3 text-xs ink-muted">
                    <span className="label-caps ink-faint">source</span> <span className="font-data">&ldquo;{line.source_snippet}&rdquo;</span>
                    {line.extraction_confidence && <span className="data-mono ml-2 ink-faint">({line.extraction_confidence} confidence)</span>}
                  </div>
                )}
                {line.deviations?.length > 0 && (
                  <div className="mt-2 text-sm text-[var(--amber-ink)]">
                    {line.deviations.map((d: any, i: number) => (
                      <div key={i} className="flex items-center gap-1.5"><ConceptIcons.exception size={12} /> {d.field}: required {d.required} — quoted {d.quoted ?? "not provided"} {d.note ? `(${d.note})` : ""}</div>
                    ))}
                  </div>
                )}
                {line.needs_review && !line.confirmed && (
                  <button onClick={() => onConfirmLine(line.id, { unit_price: line.unit_price ?? undefined, match_status: "matched" })}
                    className="label-caps mt-2 rounded-md border border-[var(--accent)]/40 px-2.5 py-1.5 text-[var(--accent)] hover:bg-[var(--accent-soft)]">
                    Confirm extracted value
                  </button>
                )}
                {line.confirmed && <div className="label-caps mt-2 text-[var(--lime-ink)]">Buyer confirmed</div>}
              </div>
            )) : <div className="text-sm ink-faint">Line-level data not available for this quote.</div>}
          </div>
          {row.warnings?.length > 0 && (
            <div className="mt-3 text-sm ink-faint">{row.warnings.map((w, i) => <div key={i}>· {w}</div>)}</div>
          )}
        </div>
      )}
    </div>
  );
}

function EnvField({ label, value }: { label: string; value: string | null | undefined }) {
  return (
    <div>
      <div className="label-caps ink-faint">{label}</div>
      <div className="data-mono mt-0.5">{value || <span className="ink-faint">Not provided</span>}</div>
    </div>
  );
}

function statusTone(status: string): "neutral" | "info" | "ok" | "warn" | "fail" {
  if (["recommendation_ready", "approved", "po_drafted", "completed"].includes(status)) return "ok";
  if (["rfqs_sent", "responses_received"].includes(status)) return "warn";
  if (["quotes_normalized", "bids_leveled"].includes(status)) return "info";
  return "neutral";
}

function EmptyInline({ message }: { message: string }) {
  return <div className="rounded-lg border border-dashed border-[var(--line-soft)] px-6 py-10 text-center text-sm ink-faint">{message}</div>;
}

function ProcessingState() {
  return (
    <div className="flex min-h-full items-center justify-center">
      <div className="w-full max-w-md rounded-lg border border-[var(--line-soft)] bg-[var(--paper-bright)] p-8">
        <div className="flex items-center gap-2.5">
          <CloudMarkOutline size={20} className="animate-pulse text-[var(--line)]" />
          <span className="label-caps ink-faint">EMMET · RECONSTRUCTING WORKSPACE</span>
        </div>
        <div className="mt-5 space-y-3">
          {["Loading persisted objects", "Rebuilding relationships", "Preparing review surfaces"].map((step, index) => (
            <div key={step} className="flex items-center gap-3">
              <span className={`h-1.5 w-1.5 rounded-full ${index === 0 ? "animate-pulse bg-[var(--accent)]" : "bg-[var(--line)]"}`} />
              <span className="data-mono ink-faint">{step}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function parseTimeline(value?: string | null): TimelineEvent[] {
  try { return value ? JSON.parse(value) : []; } catch { return []; }
}
function formatValue(value: unknown) { return typeof value === "object" ? JSON.stringify(value) : String(value); }
