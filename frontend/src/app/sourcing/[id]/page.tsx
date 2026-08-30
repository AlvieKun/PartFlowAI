"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import { BidLevelingMatrix } from "@/components/BidLevelingMatrix";
import { Timeline } from "@/components/Timeline";
import { RecommendationCard } from "@/components/RecommendationCard";
import { PurchaseOrderView } from "@/components/PurchaseOrderView";
import { BidLevelingRow, PurchaseOrder, Recommendation, SourcingRequestDetail, TimelineEvent } from "@/types";
import { ProvenanceTag, SpatialObject, WorkflowRail } from "@/components/PartFlowPrimitives";

const LABELS: Record<string, string> = { draft: "Drafting", requirements_extracted: "Requirements extracted", suppliers_found: "Suppliers found", rfqs_sent: "RFQs generated", responses_received: "Responses received", quotes_normalized: "Quotes normalized", bids_leveled: "Bids leveled", recommendation_ready: "Decision ready", approved: "Approved", po_drafted: "PO drafted", completed: "Completed" };
const STEPS = ["INTAKE", "REQUIREMENTS", "SUPPLIERS", "RFQs", "RESPONSES", "BID LEVEL", "DECISION", "PO"];

export default function Workspace() {
  const { id } = useParams<{ id: string }>();
  const [sr, setSr] = useState<SourcingRequestDetail | null>(null);
  const [rfqs, setRfqs] = useState<any[]>([]);
  const [bidLeveling, setBidLeveling] = useState<{ rows: BidLevelingRow[] } | null>(null);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<PurchaseOrder[]>([]);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [action, setAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [responding, setResponding] = useState<string | null>(null);
  const [responseText, setResponseText] = useState("");

  const load = useCallback(async () => {
    setError(null);
    try {
      const request = await api.getRequest(id); setSr(request); setTimeline(parseTimeline(request.ai_timeline));
      const [nextRfqs, nextRecs, nextPos] = await Promise.all([api.getRfqs(id), api.getRecommendations(id), api.getPurchaseOrders(id)]);
      setRfqs(nextRfqs); setRecommendations(nextRecs); setPurchaseOrders(nextPos);
      setBidLeveling(await api.getBidLeveling(id).catch(() => null));
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to load this sourcing operation."); }
    finally { setLoading(false); }
  }, [id]);
  useEffect(() => { load(); }, [load]);

  const run = async (name: string, task: () => Promise<unknown>) => { setAction(name); setError(null); try { await task(); await load(); } catch (err) { setError(err instanceof Error ? err.message : "The operation could not be completed."); } finally { setAction(null); } };
  const submitResponse = (rfqId: string) => run("response", async () => { await api.submitResponse(id, rfqId, { response_text: responseText }); setResponding(null); setResponseText(""); });
  const approve = (recId: string) => run("approve", async () => { await api.approveRecommendation(id, recId); await api.generatePo(id, recId); });
  const progress = useMemo(() => progressFor(sr?.status), [sr?.status]);

  if (loading) return <ProcessingState label="LOADING PERSISTED WORKSPACE" />;
  if (!sr) return <div className="min-h-full technical-grid flex items-center justify-center"><div className="object-surface p-10 text-center"><div className="label-caps terracotta mb-3">REQUEST NOT FOUND</div><p className="ink-muted">{error || "This sourcing request is unavailable."}</p><Link href="/" className="label-caps mt-6 inline-block terracotta">BACK TO MAP</Link></div></div>;

  return <div className="min-h-full technical-grid">
    <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-4 border-b border-[var(--line-soft)] bg-[var(--paper)]/95 px-6 py-4 backdrop-blur md:px-10"><div className="flex items-center gap-5"><Link href="/" className="label-caps ink-muted hover:terracotta">← MAP</Link><span className="h-5 w-px bg-[var(--line-soft)]" /><div><div className="label-caps terracotta">WORKSPACE / {id.slice(0, 8).toUpperCase()}</div><h1 className="text-xl font-semibold">{sr.title}</h1></div></div><div className="flex items-center gap-3"><span className="h-2 w-2 bg-[var(--lime)]" /><span className="label-caps ink-muted">{LABELS[sr.status] || sr.status}</span></div></header>
    <main className="mx-auto max-w-[1500px] px-6 py-8 md:px-10">
      {error && <div role="alert" className="mb-6 flex items-center justify-between border border-red-700 bg-red-50 px-4 py-3 text-sm text-red-800"><span>{error}</span><button onClick={() => setError(null)} aria-label="Dismiss error">×</button></div>}
      <div className="mb-8"><WorkflowRail status={sr.status} /></div>
      <section className="mb-10 grid gap-6 lg:grid-cols-[1.1fr_.9fr] lg:items-center"><div><div className="label-caps terracotta mb-3">SOURCING OBJECT / {sr.status.toUpperCase()}</div><h2 className="max-w-3xl text-4xl font-semibold tracking-tight md:text-6xl">{sr.title}</h2><p className="mt-4 max-w-2xl text-lg ink-muted">{sr.description || "A live sourcing operation connecting requirements to supplier decisions."}</p></div><div className="object-surface p-5"><div className="label-caps ink-muted mb-4">REQUEST PARAMETERS</div><div className="grid grid-cols-2 gap-4">{sr.requirements.slice(0, 4).map((req) => <div key={req.id} className="border-b border-[var(--line-soft)] pb-3"><div className="label-caps ink-muted">{req.item}</div><div className="data-mono mt-1">{req.quantity.toLocaleString()} UNITS</div></div>)}{sr.requirements.length === 0 && <div className="col-span-2 text-sm ink-muted">No extracted requirements available.</div>}</div></div></section>
      <div className="mb-8 border border-[var(--line)] bg-[var(--paper-bright)] p-4 md:p-6"><div className="mb-4 flex items-center justify-between"><div><div className="label-caps terracotta">SPATIAL WORKSPACE</div><h3 className="mt-1 text-2xl font-semibold">Requirement → supplier → decision</h3></div><span className="data-mono ink-muted">SELECT OBJECTS TO INSPECT</span></div><div className="grid gap-4 md:grid-cols-5"><SpatialObject index="01" label="REQUIREMENTS" value={`${sr.requirements.length} objects`} meta="EXTRACTED FROM SOURCE" active={progress <= 1} /><SpatialObject index="02" label="SUPPLIERS" value={`${sr.suppliers.length} candidates`} meta="AI SUGGESTED / NOT VERIFIED" active={progress === 2} /><SpatialObject index="03" label="RFQs" value={`${rfqs.length} generated`} meta="SIMULATED OUTREACH" active={progress === 3 || progress === 4} /><SpatialObject index="04" label="QUOTES" value={`${bidLeveling?.rows?.length || 0} offers`} meta="NORMALIZED TRADE-OFFS" active={progress === 5} /><SpatialObject index="05" label="DECISION / PO" value={`${recommendations.length} / ${purchaseOrders.length}`} meta="HUMAN APPROVAL REQUIRED" active={progress >= 6} /></div></div>

      <WorkspaceSection label="01 / REQUIREMENTS" title="Structured requirements" action={sr.requirements.length ? undefined : undefined}><div className="grid gap-3 md:grid-cols-2">{sr.requirements.map((req) => <div key={req.id} className="object-surface border-l-4 border-l-[var(--terracotta)] p-4"><div className="flex justify-between gap-3"><div className="font-semibold">{req.item}</div><div className="data-mono">QTY {req.quantity.toLocaleString()}</div></div><div className="mt-3 grid gap-2 text-sm ink-muted">{Object.entries(req.specifications || {}).map(([key, value]) => <div key={key}><span className="data-mono">{key}: </span>{formatValue(value)}</div>)}</div></div>)}{!sr.requirements.length && <Empty message="No requirements were extracted." />}</div></WorkspaceSection>
      <WorkspaceSection label="02 / SUPPLIER FIELD" title="AI-suggested candidates" action={sr.requirements.length && !sr.suppliers.length ? <ActionButton busy={action === "discover"} onClick={() => run("discover", () => api.discoverSuppliers(id))}>DISCOVER SUPPLIERS</ActionButton> : undefined}><div className="mb-4 border border-[#c8a100] bg-[#fff9df] p-4 text-sm text-[#725d00]"><ProvenanceTag kind="ai" /><div className="mt-1">Candidates are generated from the sourcing requirements. Supplier verification is not available in this MVP.</div></div><div className="grid gap-3 md:grid-cols-3">{sr.suppliers.map((supplier) => <div key={supplier.id} className="object-surface p-4 hover:border-[var(--terracotta)]"><div className="mb-5 flex justify-between gap-3"><div className="font-semibold">{supplier.name}</div><span className="h-2 w-2 shrink-0 bg-[var(--lime)]" /></div><div className="data-mono ink-muted">{supplier.location || "LOCATION UNKNOWN"}</div><div className="mt-3 text-sm ink-muted">{supplier.capabilities?.join(" · ") || "Capabilities not specified"}</div></div>)}{!sr.suppliers.length && <Empty message="Discover candidates after requirements are available." />}</div></WorkspaceSection>
      <WorkspaceSection label="03 / RFQ ROUTING" title="Generated RFQs" action={sr.suppliers.length && !rfqs.length ? <ActionButton busy={action === "rfqs"} onClick={() => run("rfqs", () => api.generateRfqs(id))}>GENERATE RFQs</ActionButton> : undefined}><div className="mb-4 border border-[var(--line-soft)] bg-[var(--paper-low)] p-4 text-sm ink-muted"><ProvenanceTag kind="simulated" /><div className="mt-1">Messages are generated for review. No email is sent by this MVP. Paste supplier responses manually.</div></div><div className="space-y-3">{rfqs.map((rfq) => <div key={rfq.id} className="object-surface p-4"><div className="flex flex-wrap items-center justify-between gap-3"><div><div className="font-semibold">{rfq.supplier_name || "Supplier"}</div><div className="data-mono ink-muted">{rfq.subject}</div></div><span className="label-caps border border-[var(--line-soft)] px-2 py-1 ink-muted">SIMULATED</span></div>{rfq.message_body && <details className="mt-4"><summary className="label-caps cursor-pointer terracotta">INSPECT MESSAGE</summary><pre className="mt-3 whitespace-pre-wrap border-t border-[var(--line-soft)] pt-3 text-sm ink-muted">{rfq.message_body}</pre></details>}{responding === rfq.id ? <div className="mt-4 border-t border-[var(--line-soft)] pt-4"><textarea value={responseText} onChange={(e) => setResponseText(e.target.value)} rows={5} placeholder="Paste supplier response text..." className="w-full resize-none border border-[var(--line)] bg-[var(--paper)] p-3 font-data text-sm outline-none focus:border-[var(--terracotta)]" /><div className="mt-3 flex gap-3"><ActionButton busy={action === "response"} disabled={!responseText.trim()} onClick={() => submitResponse(rfq.id)}>SUBMIT & EXTRACT</ActionButton><button onClick={() => setResponding(null)} className="label-caps ink-muted">CANCEL</button></div></div> : <button onClick={() => setResponding(rfq.id)} className="label-caps mt-4 terracotta">+ PASTE SUPPLIER RESPONSE</button>}</div>)}{!rfqs.length && <Empty message="Generate RFQs after supplier discovery." />}</div></WorkspaceSection>
      <WorkspaceSection label="04 / TRADE-OFF LANDSCAPE" title="Bid leveling" action={<ActionButton busy={action === "leveling"} onClick={() => run("leveling", () => api.getBidLeveling(id))}>COMPUTE BID LEVELING</ActionButton>}>{bidLeveling?.rows?.length ? <BidLevelingMatrix rows={bidLeveling.rows} /> : <Empty message="Supplier quotes will appear here for comparison." />}</WorkspaceSection>
      <WorkspaceSection label="05 / DECISION NODE" title="Recommendation & approval" action={bidLeveling?.rows?.length && !recommendations.length ? <ActionButton busy={action === "recommend"} onClick={() => run("recommend", () => api.createRecommendation(id))}>GENERATE RECOMMENDATION</ActionButton> : undefined}>{recommendations.length ? <div className="space-y-4">{recommendations.map((rec) => <RecommendationCard key={rec.id} recommendation={rec} onApprove={rec.status === "approved" ? undefined : () => approve(rec.id)} approving={action === "approve"} />)}</div> : <Empty message="A recommendation appears after usable quotes are leveled." />}</WorkspaceSection>
      <WorkspaceSection label="06 / ASSEMBLY" title="Draft purchase order">{purchaseOrders.length ? purchaseOrders.map((po) => <PurchaseOrderView key={po.id} po={po} />) : <Empty message="The draft PO is created only after explicit recommendation approval." />}</WorkspaceSection>
      <section className="mt-8 border-t border-[var(--line)] pt-6"><div className="label-caps terracotta mb-4">ACTIVITY / PERSISTED TIMELINE</div><Timeline events={timeline} /></section>
    </main>
  </div>;
}

function WorkspaceSection({ label, title, action, children }: { label: string; title: string; action?: React.ReactNode; children: React.ReactNode }) { return <section className="mb-5 border border-[var(--line-soft)] bg-[var(--paper)]"><header className="flex flex-wrap items-end justify-between gap-4 border-b border-[var(--line-soft)] p-5"><div><div className="label-caps terracotta">{label}</div><h3 className="mt-1 text-2xl font-semibold">{title}</h3></div>{action}</header><div className="p-5">{children}</div></section>; }
function ActionButton({ busy, disabled, onClick, children }: { busy?: boolean; disabled?: boolean; onClick: () => void; children: React.ReactNode }) { return <button disabled={busy || disabled} onClick={onClick} className="label-caps border border-[var(--terracotta)] bg-[var(--terracotta)] px-4 py-2 text-white disabled:opacity-40">{busy ? "PROCESSING..." : children}</button>; }
function Empty({ message }: { message: string }) { return <div className="border border-dashed border-[var(--line-soft)] p-8 text-center text-sm ink-muted">{message}</div>; }
function ProcessingState({ label }: { label: string }) { return <div className="min-h-full technical-grid flex items-center justify-center"><div className="object-surface w-full max-w-xl p-10"><div className="label-caps terracotta mb-6">PARTFLOW / PROCESSING</div><div className="space-y-4">{["LOADING PERSISTED OBJECTS", "RECONSTRUCTING RELATIONSHIPS", "READY FOR INSPECTION"].map((step, index) => <div key={step} className="flex items-center gap-3"><span className={`h-2 w-2 ${index === 0 ? "bg-[var(--terracotta)] animate-pulse" : "border border-[var(--line)]"}`} /><span className="data-mono ink-muted">{index === 0 ? label : step}</span></div>)}</div></div></div>; }
function progressFor(status?: string) { const order = ["draft", "requirements_extracted", "suppliers_found", "rfqs_sent", "responses_received", "quotes_normalized", "bids_leveled", "recommendation_ready", "approved", "po_drafted", "completed"]; const value = order.indexOf(status || "draft"); return Math.min(STEPS.length - 1, Math.max(0, value)); }
function parseTimeline(value?: string | null): TimelineEvent[] { try { return value ? JSON.parse(value) : []; } catch { return []; } }
function formatValue(value: unknown) { return typeof value === "object" ? JSON.stringify(value) : String(value); }
