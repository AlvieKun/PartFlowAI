"use client";

import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { ProviderIcon, EmmetCloud } from "@/components/ConnectionIcons";

interface Connection {
  key: string;
  name: string;
  vendor: string;
  category: string;
  flows: string[];
  auth: string;
  status: string;
  configured: boolean;
  capabilities: Array<{ key: string; label: string; enabled: boolean }>;
  data_in: string[];
  data_out: string[];
}

interface ConnectionsData {
  connections: Connection[];
  summary: { connected: number; not_connected: number; needs_attention: number };
  disclaimer: string;
}

interface ConnectionDetail extends Connection {
  setup_instructions?: string;
}

const FLOW_LABELS: Record<string, string> = { import: "IMPORTS", export: "EXPORTS", notify: "NOTIFIES", draft: "DRAFTS" };

export default function ConnectionsWorkspace() {
  const [data, setData] = useState<ConnectionsData | null>(null);
  const [detail, setDetail] = useState<ConnectionDetail | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const load = async () => {
    try {
      setData(await api.getConnections());
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load connections.");
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => { load(); }, []);

  const openDetail = async (key: string) => {
    setSelected(key);
    setActionMsg(null);
    try {
      setDetail(await api.getConnection(key));
    } catch {
      const local = data?.connections.find((c) => c.key === key);
      if (local) setDetail(local);
    }
  };

  const disconnect = async (key: string) => {
    try {
      const result = await api.disconnectConnection(key);
      setActionMsg(result.message);
      await load();
    } catch (err) {
      setActionMsg(err instanceof Error ? err.message : "Action failed.");
    }
  };

  const byCategory = useMemo(() => {
    const map: Record<string, Connection[]> = {};
    for (const c of data?.connections || []) (map[c.category] ||= []).push(c);
    return map;
  }, [data]);

  if (loading) {
    return (
      <div className="min-h-full technical-grid flex items-center justify-center">
        <div className="label-caps ink-muted">LOADING CONNECTION REGISTRY...</div>
      </div>
    );
  }

  return (
    <div className="min-h-full technical-grid">
      <header className="border-b border-[var(--line-soft)] bg-[var(--paper)] px-6 py-8 md:px-10">
        <div className="mx-auto max-w-[1500px]">
          <div className="label-caps terracotta mb-3">INTEGRATIONS / SOURCING PERIPHERY</div>
          <h1 className="text-4xl font-semibold tracking-tight md:text-5xl">Connections.</h1>
          <p className="mt-2 max-w-2xl text-lg ink-muted">
            What Emmet is connected to, what information flows through each connection, and what each one can do.
            Emails, spreadsheets, drawings and messages converge here and become a defensible sourcing decision.
          </p>
          <div className="mt-4 flex flex-wrap gap-5 border border-[var(--line-soft)] bg-[var(--paper-bright)] p-3">
            <div className="data-mono terracotta">{data?.summary.connected ?? 0} CONNECTED</div>
            <div className="data-mono ink-muted">{data?.summary.not_connected ?? 0} NOT CONNECTED</div>
            <div className="data-mono ink-muted">{data?.summary.needs_attention ?? 0} NEEDS ATTENTION</div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1500px] px-6 py-8 md:px-10">
        {error && <div role="alert" className="mb-6 border border-red-700 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}

        {/* ---- Connection graph ---- */}
        <section className="mb-10 border border-[var(--line)] bg-[var(--paper-bright)] p-6 md:p-10">
          <div className="mb-6 flex items-end justify-between border-b border-[var(--line-soft)] pb-3">
            <div>
              <div className="label-caps terracotta">DATA FLOW MAP</div>
              <h2 className="mt-1 text-2xl font-semibold">Where sourcing information comes from</h2>
            </div>
            <div className="data-mono ink-muted">SELECT A NODE TO TRACE ITS FLOW</div>
          </div>

          <ConnectionGraph
            connections={data?.connections || []}
            selected={selected}
            onSelect={openDetail}
          />
        </section>

        {/* ---- Connection grid ---- */}
        <section className="space-y-8">
          {["email", "spreadsheets", "files", "chat", "calendar"].map((category) =>
            byCategory[category]?.length ? (
              <div key={category}>
                <div className="mb-3 flex items-end justify-between border-b border-[var(--line)] pb-2">
                  <h2 className="text-xl font-semibold capitalize">{category === "spreadsheets" ? "Spreadsheets" : `${category} tools`}</h2>
                  <span className="data-mono ink-muted">{byCategory[category].length} PROVIDER{byCategory[category].length > 1 ? "S" : ""}</span>
                </div>
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {byCategory[category].map((connection) => (
                    <ConnectionCard
                      key={connection.key}
                      connection={connection}
                      selected={selected === connection.key}
                      onClick={() => openDetail(connection.key)}
                    />
                  ))}
                </div>
              </div>
            ) : null,
          )}
        </section>

        <div className="mt-10 border border-[var(--line-soft)] bg-[var(--paper-low)] p-4 text-sm ink-muted">
          {data?.disclaimer}
        </div>
      </main>

      {/* ---- Detail drawer ---- */}
      {detail && (
        <ConnectionDrawer
          detail={detail}
          actionMsg={actionMsg}
          onClose={() => { setDetail(null); setSelected(null); setActionMsg(null); }}
          onDisconnect={() => disconnect(detail.key)}
        />
      )}
    </div>
  );
}

/* ---------------------------------------------------------------------------
 * Connection graph — desktop: spatial map around the Emmet cloud anchor.
 * Mobile: collapses to a vertical flow list (same information architecture).
 * ------------------------------------------------------------------------- */

function ConnectionGraph({ connections, selected, onSelect }: {
  connections: Connection[];
  selected: string | null;
  onSelect: (key: string) => void;
}) {
  const find = (key: string) => connections.find((c) => c.key === key);
  const gmail = find("gmail"); const outlook = find("outlook");
  const excel = find("excel"); const drive = find("google_drive"); const onedrive = find("onedrive");
  const chat = [find("slack"), find("teams")].filter(Boolean) as Connection[];
  const cal = [find("gcal"), find("mcal")].filter(Boolean) as Connection[];

  const dim = (key: string) => (selected && selected !== key ? "opacity-30" : "opacity-100");
  const edgeActive = (key: string) => (selected === key ? "border-[var(--terracotta)]" : "border-[var(--line-soft)]");
  const flowLabel = (key: string) => {
    const c = find(key);
    if (!c) return "";
    if (c.category === "email") return selected === key ? "SUPPLIER EMAILS / RFQs" : "EMAILS";
    if (c.key === "excel") return selected === key ? "BOMs / QUOTES ↕ EXPORTS" : "BOMs / QUOTES";
    if (c.category === "files") return selected === key ? "DRAWINGS / DOCS" : "DOCUMENTS";
    if (c.category === "chat") return selected === key ? "ALERTS / EXCEPTIONS / DEEP LINKS" : "NOTIFICATIONS";
    return selected === key ? "DEADLINES / FOLLOW-UPS" : "DEADLINES";
  };

  return (
    <>
      {/* Desktop spatial graph */}
      <div className="hidden lg:block">
        <div className="relative grid grid-cols-[1fr_auto_1fr] gap-x-10 gap-y-6">
          {/* Top row: email */}
          <div />
          <div className={`flex flex-col items-center transition-opacity ${dim(gmail?.key || "")} ${dim(outlook?.key || "")}`}>
            <div className="flex gap-6">
              {gmail && <GraphNode node={gmail} selected={selected === gmail.key} onClick={() => onSelect(gmail.key)} />}
              {outlook && <GraphNode node={outlook} selected={selected === outlook.key} onClick={() => onSelect(outlook.key)} />}
            </div>
            <div className={`mt-2 h-8 w-px border-l-2 border-dashed ${edgeActive(gmail?.key || "")}`} />
            <div className="label-caps ink-muted">{gmail && flowLabel(gmail.key)}</div>
          </div>
          <div />

          {/* Middle row: excel | EMMET | drive */}
          <div className={`flex flex-col items-start gap-6 transition-opacity ${dim(excel?.key || "")}`}>
            {excel && <GraphNode node={excel} selected={selected === excel.key} onClick={() => onSelect(excel.key)} />}
          </div>
          <div className="flex flex-col items-center">
            <div className="border border-[var(--line)] bg-[var(--paper)] px-8 py-6">
              <EmmetCloud size={72} active={!selected || selected === "emmet"} />
              <div className="mt-2 text-center text-sm font-semibold">Emmet</div>
              <div className="label-caps text-center ink-muted">SOURCING WORKSPACE</div>
            </div>
          </div>
          <div className={`flex flex-col items-end gap-6 transition-opacity ${dim(drive?.key || "")} ${dim(onedrive?.key || "")}`}>
            {drive && <GraphNode node={drive} selected={selected === drive.key} onClick={() => onSelect(drive.key)} />}
            {onedrive && <GraphNode node={onedrive} selected={selected === onedrive.key} onClick={() => onSelect(onedrive.key)} />}
          </div>

          {/* Bottom rows: chat + calendar */}
          <div />
          <div className="flex flex-col items-center">
            <div className={`h-8 w-px border-l-2 border-dashed ${edgeActive(chat[0]?.key || "")}`} />
            <div className="label-caps ink-muted">{chat[0] && flowLabel(chat[0].key)}</div>
            <div className="mt-2 flex gap-6">
              {chat.map((c) => (
                <div key={c.key} className={`transition-opacity ${dim(c.key)}`}>
                  <GraphNode node={c} selected={selected === c.key} onClick={() => onSelect(c.key)} />
                </div>
              ))}
              <span className="mx-2 w-px self-stretch bg-[var(--line-soft)]" />
              {cal.map((c) => (
                <div key={c.key} className={`transition-opacity ${dim(c.key)}`}>
                  <GraphNode node={c} selected={selected === c.key} onClick={() => onSelect(c.key)} />
                </div>
              ))}
            </div>
          </div>
          <div />
        </div>
      </div>

      {/* Mobile/vertical flow list */}
      <div className="lg:hidden">
        <div className="mb-4 flex justify-center border border-[var(--line)] bg-[var(--paper)] p-4">
          <div className="text-center">
            <EmmetCloud size={56} />
            <div className="mt-1 text-sm font-semibold">Emmet</div>
          </div>
        </div>
        <div className="space-y-2">
          {connections.map((c) => (
            <button key={c.key} onClick={() => onSelect(c.key)}
              className={`flex w-full items-center gap-3 border p-3 text-left ${selected === c.key ? "border-[var(--terracotta)]" : "border-[var(--line-soft)]"}`}>
              <ProviderIcon providerKey={c.key} size={22} />
              <div className="min-w-0 flex-1">
                <div className="text-sm font-semibold">{c.name}</div>
                <div className="text-xs ink-muted">{flowLabel(c.key)}</div>
              </div>
              <StatusDot status={c.status} />
            </button>
          ))}
        </div>
      </div>
    </>
  );
}

function GraphNode({ node, selected, onClick }: { node: Connection; selected: boolean; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={`w-[150px] border bg-[var(--paper)] p-3 text-center transition-all hover:border-[var(--terracotta)] ${selected ? "border-[var(--terracotta)] shadow-[4px_4px_0_0_var(--terracotta-light)]" : "border-[var(--line-soft)]"}`}
    >
      <div className="mb-2 flex justify-center"><ProviderIcon providerKey={node.key} size={28} /></div>
      <div className="text-sm font-semibold">{node.name}</div>
      <div className="mt-1.5 flex justify-center"><StatusDot status={node.status} withLabel /></div>
      <div className="label-caps mt-2 truncate ink-muted">{node.data_in[0] || node.data_out[0] || ""}</div>
    </button>
  );
}

function StatusDot({ status, withLabel = false }: { status: string; withLabel?: boolean }) {
  const map: Record<string, { dot: string; ring: string; label: string; text: string }> = {
    connected: { dot: "bg-[var(--lime-ink)]", ring: "", label: "Connected", text: "text-[var(--lime-ink)]" },
    needs_attention: { dot: "bg-[var(--amber)]", ring: "animate-pulse", label: "Reconnect required", text: "text-[var(--amber-ink)]" },
    not_connected: { dot: "bg-transparent border border-[var(--line)]", ring: "", label: "Not connected", text: "ink-muted" },
    action_required: { dot: "bg-red-700", ring: "", label: "Action required", text: "text-red-700" },
  };
  const s = map[status] || map.not_connected;
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className={`h-2 w-2 ${s.dot} ${s.ring}`} aria-hidden />
      {withLabel && <span className={`label-caps ${s.text}`}>{s.label}</span>}
    </span>
  );
}

function ConnectionCard({ connection, selected, onClick }: { connection: Connection; selected: boolean; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className={`border bg-[var(--paper-bright)] p-4 text-left transition-colors hover:border-[var(--terracotta)] ${selected ? "border-[var(--terracotta)]" : "border-[var(--line-soft)]"}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <ProviderIcon providerKey={connection.key} size={26} />
          <div>
            <div className="font-semibold">{connection.name}</div>
            <div className="label-caps ink-muted">{connection.vendor}</div>
          </div>
        </div>
        <StatusDot status={connection.status} />
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {connection.flows.map((flow) => (
          <span key={flow} className="label-caps border border-[var(--line-soft)] px-1.5 py-0.5 ink-muted">{FLOW_LABELS[flow] || flow}</span>
        ))}
      </div>
      <div className="mt-3 text-sm ink-muted">
        {connection.data_in.length > 0 && <div>↓ {connection.data_in.join(" · ")}</div>}
        {connection.data_out.length > 0 && <div>↑ {connection.data_out.join(" · ")}</div>}
      </div>
    </button>
  );
}

function ConnectionDrawer({ detail, actionMsg, onClose, onDisconnect }: {
  detail: ConnectionDetail;
  actionMsg: string | null;
  onClose: () => void;
  onDisconnect: () => void;
}) {
  return (
    <div className="fixed inset-0 z-40 flex justify-end" role="dialog" aria-modal="true" aria-label={`${detail.name} connection details`}>
      <div className="absolute inset-0 bg-black/20" onClick={onClose} />
      <aside className="relative h-full w-full max-w-md overflow-y-auto border-l border-[var(--line)] bg-[var(--paper-bright)] shadow-2xl">
        <header className="sticky top-0 flex items-start justify-between gap-4 border-b border-[var(--line-soft)] bg-[var(--paper-bright)] p-5">
          <div className="flex items-center gap-3">
            <ProviderIcon providerKey={detail.key} size={34} />
            <div>
              <div className="text-xl font-semibold">{detail.name}</div>
              <div className="label-caps ink-muted">{detail.vendor}</div>
            </div>
          </div>
          <button onClick={onClose} className="label-caps ink-muted hover:terracotta" aria-label="Close details">×</button>
        </header>

        <div className="p-5">
          <div className="mb-5 flex items-center justify-between border border-[var(--line-soft)] bg-[var(--paper)] p-3">
            <StatusDot status={detail.status} withLabel />
            <span className="data-mono ink-muted">{detail.auth === "oauth" ? "OAUTH" : detail.auth === "file" ? "FILE WORKFLOW" : "BOT"}</span>
          </div>

          {detail.status === "not_connected" ? (
            <div className="mb-5 border border-[var(--line-soft)] bg-[var(--paper-low)] p-4">
              <div className="label-caps ink-muted mb-2">SETUP</div>
              <p className="text-sm ink-muted">{detail.setup_instructions || `${detail.name} is not connected in this environment.`}</p>
              <div className="mt-3 flex gap-2">
                <button disabled className="label-caps border border-[var(--line-soft)] px-4 py-2 text-gray-400">CONNECT {detail.name.toUpperCase()} / CREDENTIALS REQUIRED</button>
              </div>
            </div>
          ) : (
            <div className="mb-5 border border-[var(--lime-ink)] bg-[#f4fbf4] p-4 text-sm text-[var(--lime-ink)]">
              ✓ {detail.name} is active as a built-in file workflow.
            </div>
          )}

          {actionMsg && <div className="mb-5 border border-[var(--line-soft)] bg-[var(--paper-low)] p-3 text-sm ink-muted">{actionMsg}</div>}

          <div className="mb-5">
            <div className="label-caps terracotta mb-3">CAPABILITIES</div>
            <div className="space-y-2">
              {detail.capabilities.map((cap) => (
                <div key={cap.key} className="flex items-center gap-2 text-sm">
                  <span className={cap.enabled ? "text-[var(--lime-ink)]" : "text-gray-300"}>{cap.enabled ? "✓" : "✗"}</span>
                  <span className={cap.enabled ? "" : "ink-muted line-through"}>{cap.label}</span>
                  {!cap.enabled && <span className="label-caps ml-auto ink-muted">COMING LATER</span>}
                </div>
              ))}
            </div>
          </div>

          <div className="mb-5 grid gap-4">
            {detail.data_in.length > 0 && (
              <div className="border border-[var(--line-soft)] bg-[var(--paper)] p-3">
                <div className="label-caps ink-muted mb-2">FLOWS INTO EMMET</div>
                <div className="text-sm">{detail.data_in.join(" · ")}</div>
              </div>
            )}
            {detail.data_out.length > 0 && (
              <div className="border border-[var(--line-soft)] bg-[var(--paper)] p-3">
                <div className="label-caps ink-muted mb-2">FLOWS OUT OF EMMET</div>
                <div className="text-sm">{detail.data_out.join(" · ")}</div>
              </div>
            )}
          </div>

          {detail.auth !== "file" && (
            <footer className="border-t border-[var(--line-soft)] pt-4">
              <button onClick={onDisconnect} className="label-caps w-full border border-red-700 px-4 py-2 text-red-700 hover:bg-red-50">
                DISCONNECT
              </button>
            </footer>
          )}
        </div>
      </aside>
    </div>
  );
}
