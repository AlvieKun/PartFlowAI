"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { DashboardStats, SourcingRequest } from "@/types";
import { ProvenanceTag } from "@/components/PartFlowPrimitives";

const STATUS_LABELS: Record<string, string> = {
  draft: "Drafting", requirements_extracted: "Requirements", suppliers_found: "Suppliers found",
  rfqs_sent: "RFQs generated", responses_received: "Responses", quotes_normalized: "Quotes normalized",
  bids_leveled: "Bid leveled", recommendation_ready: "Decision ready", approved: "Approved",
  po_drafted: "PO drafted", completed: "Completed",
};

const STAGES = ["Drafting", "Review", "Suppliers", "Responses", "Analysis"];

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

  const active = useMemo(() => requests.filter((request) => request.status !== "completed"), [requests]);
  const stageIndex = (status: string) => {
    if (["draft"].includes(status)) return 0;
    if (["requirements_extracted", "recommendation_ready", "approved"].includes(status)) return 1;
    if (["suppliers_found"].includes(status)) return 2;
    if (["rfqs_sent", "responses_received"].includes(status)) return 3;
    return 4;
  };

  if (loading) return <div className="min-h-full technical-grid flex items-center justify-center"><div className="label-caps ink-muted">Loading operations / connecting...</div></div>;

  return (
    <div className="min-h-full technical-grid">
      <header className="border-b border-[var(--line-soft)] bg-[var(--paper)] px-6 py-8 md:px-10">
        <div className="mx-auto max-w-[1500px] flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="label-caps terracotta mb-3">SOURCING / OPERATIONS MAP</div>
            <h1 className="text-4xl font-semibold tracking-tight md:text-5xl">Active operations.</h1>
            <p className="mt-2 max-w-xl text-lg ink-muted">A spatial view of every sourcing request moving through the decision path.</p>
          </div>
          <Link href="/new" className="label-caps inline-flex w-fit items-center gap-3 border border-[var(--terracotta)] bg-[var(--terracotta)] px-5 py-3 text-white hover:bg-[#c54f2c]">+ NEW REQUEST</Link>
        </div>
      </header>

      <main className="mx-auto max-w-[1500px] px-6 py-8 md:px-10">
        {error && <div role="alert" className="mb-6 border border-red-700 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}
        <section className="mb-10 grid grid-cols-2 border border-[var(--line-soft)] bg-[var(--paper-bright)] md:grid-cols-4">
          <Metric label="Active sourcing" value={stats?.active ?? active.length} />
          <Metric label="Awaiting responses" value={stats?.awaiting_responses ?? 0} />
          <Metric label="Ready for review" value={stats?.ready_for_review ?? 0} />
          <Metric label="Completed" value={stats?.completed ?? 0} />
        </section>

        <div className="mb-4 flex items-end justify-between border-b border-[var(--line)] pb-3">
          <div><div className="label-caps ink-muted">LIVE FIELD</div><h2 className="mt-1 text-2xl font-semibold">Portfolio map</h2></div>
          <div className="data-mono ink-muted">{active.length.toString().padStart(2, "0")} ACTIVE NODES</div>
        </div>
        <div className="overflow-x-auto border border-[var(--line-soft)] bg-[var(--paper-bright)]">
          <div className="min-w-[820px]">
            <div className="grid grid-cols-5 border-b border-[var(--line-soft)] bg-[var(--paper-low)]">
              {STAGES.map((stage) => <div key={stage} className="label-caps border-r border-[var(--line-soft)] px-4 py-3 text-center ink-muted last:border-0">{stage}</div>)}
            </div>
            <div className="relative min-h-[340px] bg-[linear-gradient(to_right,rgba(139,113,106,.08)_1px,transparent_1px),linear-gradient(to_bottom,rgba(139,113,106,.08)_1px,transparent_1px)] bg-[size:40px_40px] p-5">
              {active.length === 0 ? <EmptyPortfolio /> : <div className="grid gap-5 md:grid-cols-2">{active.map((request) => <OperationNode key={request.id} request={request} stage={stageIndex(request.status)} />)}</div>}
            </div>
          </div>
        </div>

        <section className="mt-10">
          <div className="mb-4 flex items-end justify-between border-b border-[var(--line)] pb-3"><div><div className="label-caps ink-muted">DECISION LEDGER</div><h2 className="mt-1 text-2xl font-semibold">Recent requests</h2></div><div className="data-mono ink-muted">{requests.length.toString().padStart(2, "0")} RECORDS</div></div>
          <div className="border border-[var(--line-soft)] bg-[var(--paper-bright)]">{requests.length === 0 ? <EmptyPortfolio /> : requests.map((request) => <Link key={request.id} href={`/sourcing/${request.id}`} className="grid gap-2 border-b border-[var(--line-soft)] p-5 transition-colors hover:bg-[var(--paper-low)] md:grid-cols-[1fr_180px_160px] md:items-center last:border-0"><div><div className="data-mono terracotta">{request.id.slice(0, 8).toUpperCase()}</div><div className="mt-1 text-lg font-semibold">{request.title}</div><div className="text-sm ink-muted">{request.description || "No additional context recorded."}</div></div><div className="flex items-center gap-2"><div className="label-caps ink-muted">{STATUS_LABELS[request.status] || request.status}</div>{request.status !== "completed" && <ProvenanceTag kind="ai" />}</div><div className="data-mono md:text-right">{new Date(request.created_at).toLocaleDateString()}</div></Link>)}</div>
        </section>
      </main>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) { return <div className="border-r border-[var(--line-soft)] p-5 last:border-0"><div className="data-mono terracotta text-3xl font-bold">{value}</div><div className="label-caps mt-2 ink-muted">{label}</div></div>; }
function OperationNode({ request, stage }: { request: SourcingRequest; stage: number }) { return <Link href={`/sourcing/${request.id}`} className="relative border border-[var(--line)] bg-[var(--paper)] p-4 hover:border-[var(--terracotta)]"><div className="mb-4 flex items-start justify-between gap-4"><div><div className="data-mono terracotta">REQ-{request.id.slice(0, 6).toUpperCase()}</div><div className="mt-1 text-lg font-semibold">{request.title}</div></div><span className="h-2 w-2 bg-[var(--lime)]" /></div><div className="mb-3 flex items-center gap-1">{STAGES.map((item, index) => <span key={item} className={`h-1 flex-1 ${index <= stage ? "bg-[var(--terracotta)]" : "bg-[var(--line-soft)]"}`} />)}</div><div className="flex justify-between"><span className="label-caps ink-muted">{STATUS_LABELS[request.status] || request.status}</span><span className="data-mono">{new Date(request.created_at).toLocaleDateString()}</span></div></Link>; }
function EmptyPortfolio() { return <div className="flex min-h-[180px] flex-col items-center justify-center p-10 text-center"><div className="mb-4 text-4xl text-[var(--line)]">◇</div><div className="text-lg font-semibold">No active sourcing nodes.</div><div className="mt-1 text-sm ink-muted">Initiate a request to populate the operations map.</div><Link href="/new" className="label-caps mt-6 border border-[var(--terracotta)] px-4 py-2 terracotta">START INTAKE</Link></div>; }
