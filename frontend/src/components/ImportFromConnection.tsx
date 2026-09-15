"use client";

import { useEffect, useState } from "react";
import { GmailIcon, GoogleDriveIcon } from "@/components/ConnectionIcons";
import { api } from "@/lib/api";
import { DemoEmail, DemoFile } from "@/types";

/**
 * Import panels for the Connections workflow. Real OAuth is not configured in
 * the MVP: these panels use clearly-labelled demo fixtures that flow through
 * the REAL intake/quote-ingestion pipelines, never fake success states.
 */

export function EmailImportPanel({ sourcingRequestId, onImported }: {
  sourcingRequestId?: string;
  onImported: (result: { imported: boolean; kind?: string; sourcing_request_id?: string; reason?: string }) => void;
}) {
  const [emails, setEmails] = useState<DemoEmail[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [selected, setSelected] = useState<DemoEmail | null>(null);

  const load = () => api.getEmailMessages().then((d) => setEmails(d.emails)).catch((e) => setError(e instanceof Error ? e.message : "Failed to load email fixtures"));

  useEffect(() => { load(); }, []);

  const importMessage = async (message: DemoEmail) => {
    setBusy(message.id); setError(null);
    try {
      const result = await api.importEmail(message.id, sourcingRequestId);
      onImported(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import failed.");
    } finally { setBusy(null); }
  };

  return (
    <div className="border border-[var(--line)] bg-[var(--paper-bright)]">
      <header className="flex items-center justify-between border-b border-[var(--line-soft)] p-4">
        <div className="flex items-center gap-3">
          <GmailIcon size={22} />
          <div>
            <div className="font-semibold text-sm">Import from Email</div>
            <div className="label-caps ink-muted">SOURCING INBOX · DEMO FIXTURES</div>
          </div>
        </div>
        <button onClick={load} className="label-caps ink-muted hover:terracotta">REFRESH</button>
      </header>
      <div className="border-b border-[var(--amber)] bg-[var(--amber-soft)] px-4 py-2 text-xs text-[var(--amber-ink)]">
        Demo fixtures — sample emails for exercising the import workflow. Real Gmail/Outlook OAuth is not configured; connecting requires server-side credentials.
      </div>
      {error && <div className="p-4 text-sm text-red-800">{error}</div>}
      <div className="divide-y divide-[var(--line-soft)]">
        {(emails || []).map((email) => (
          <div key={email.id} className="p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="min-w-0">
                <div className="text-sm font-semibold">{email.subject}</div>
                <div className="data-mono text-xs ink-muted">{email.from_name} &lt;{email.from_email}&gt; · {new Date(email.date).toLocaleString()}</div>
                <div className="mt-1 text-sm ink-muted">{email.preview}</div>
                {email.attachments.length > 0 && (
                  <div className="mt-1 flex flex-wrap gap-2">
                    {email.attachments.map((a) => <span key={a} className="data-mono border border-[var(--line-soft)] px-1.5 py-0.5 text-xs ink-muted">✓ {a}</span>)}
                  </div>
                )}
              </div>
              <span className="label-caps border border-[var(--line-soft)] px-2 py-1 ink-muted">
                {email.kind === "supplier_response" ? "SUPPLIER RESPONSE" : "RFQ REQUEST"}
              </span>
            </div>
            {selected?.id === email.id ? (
              <div className="mt-3 border border-[var(--terracotta)] bg-[var(--paper-low)] p-3">
                <div className="label-caps terracotta mb-2">EMMET DETECTED</div>
                <div className="data-mono text-sm">
                  RFQ: {email.rfq_hint || "New sourcing request"}<br />
                  Supplier: {email.supplier_hint || "From sender address"}
                </div>
                <div className="mt-3 flex gap-2">
                  <button onClick={() => importMessage(email)} disabled={busy === email.id}
                    className="label-caps border border-[var(--terracotta)] bg-[var(--terracotta)] px-3 py-1.5 text-white disabled:opacity-50">
                    {busy === email.id ? "IMPORTING..." : "REVIEW IMPORT →"}
                  </button>
                  <button onClick={() => setSelected(null)} className="label-caps ink-muted">CANCEL</button>
                </div>
              </div>
            ) : (
              <button onClick={() => setSelected(email)} className="label-caps mt-3 terracotta">SELECT</button>
            )}
          </div>
        ))}
        {emails && !emails.length && <div className="p-4 text-sm ink-muted">No demo emails available.</div>}
      </div>
    </div>
  );
}

export function DriveImportPanel({ onNote }: { onNote: (message: string) => void }) {
  const [files, setFiles] = useState<DemoFile[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => api.getDriveFiles().then((d) => setFiles(d.files)).catch((e) => setError(e instanceof Error ? e.message : "Failed to load Drive fixtures"));
  useEffect(() => { load(); }, []);

  return (
    <div className="border border-[var(--line)] bg-[var(--paper-bright)]">
      <header className="flex items-center justify-between border-b border-[var(--line-soft)] p-4">
        <div className="flex items-center gap-3">
          <GoogleDriveIcon size={22} />
          <div>
            <div className="font-semibold text-sm">Import from Drive</div>
            <div className="label-caps ink-muted">DOCUMENTS · DEMO FIXTURES</div>
          </div>
        </div>
        <button onClick={load} className="label-caps ink-muted hover:terracotta">REFRESH</button>
      </header>
      <div className="border-b border-[var(--amber)] bg-[var(--amber-soft)] px-4 py-2 text-xs text-[var(--amber-ink)]">
        Demo fixtures — sample files. Provenance is retained when files enter the workflow; continuous folder sync is not part of the MVP.
      </div>
      {error && <div className="p-4 text-sm text-red-800">{error}</div>}
      <div className="divide-y divide-[var(--line-soft)]">
        {(files || []).map((file) => (
          <div key={file.id} className="flex flex-wrap items-center justify-between gap-2 p-3">
            <div>
              <div className="text-sm font-semibold">{file.name}</div>
              <div className="data-mono text-xs ink-muted">{file.kind.toUpperCase()} · {file.size} · {new Date(file.modified).toLocaleDateString()}{file.match_hint ? ` · matches ${file.match_hint}` : ""}</div>
            </div>
            <button
              onClick={() => onNote(`${file.name} — available via direct upload while Drive OAuth is not configured. Provenance will be recorded on import.`)}
              className="label-caps border border-[var(--line)] px-2 py-1 hover:border-[var(--terracotta)]">
              VIEW PROVENANCE
            </button>
          </div>
        ))}
        {files && !files.length && <div className="p-4 text-sm ink-muted">No demo files available.</div>}
      </div>
    </div>
  );
}
