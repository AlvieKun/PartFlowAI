"use client";

import { useState, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

const processingSteps = ["UNDERSTANDING REQUEST", "STRUCTURING REQUIREMENTS", "PREPARING SOURCING WORKSPACE"];

export default function NewRequest() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [title, setTitle] = useState("");
  const [textInput, setTextInput] = useState("");
  const [description, setDescription] = useState("");
  const [requiredDate, setRequiredDate] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const chooseFile = (next: File | undefined) => { if (next) { setFile(next); if (!title) setTitle(next.name.replace(/\.[^.]+$/, "")); } };
  const handleDrop = useCallback((event: React.DragEvent) => { event.preventDefault(); setDragOver(false); chooseFile(event.dataTransfer.files[0]); }, [title]);
  const submit = async (event: React.FormEvent) => {
    event.preventDefault(); setError(null);
    if (!title.trim()) return setError("Add a title for this sourcing request.");
    if (!textInput.trim() && !file) return setError("Add source text or upload an RFQ/BOM.");
    setSubmitting(true);
    try { const result = await api.createRequest({ title: title.trim(), description: description.trim() || undefined, text_input: textInput.trim() || undefined, required_date: requiredDate || undefined, file: file || undefined }); router.push(`/sourcing/${result.id}`); }
    catch (err) { setError(err instanceof Error ? err.message : "Intake could not be completed."); setSubmitting(false); }
  };

  return <div className="min-h-full technical-grid px-6 py-8 md:px-10 md:py-12">
    <div className="mx-auto max-w-[1450px]">
      <div className="mb-8 border-b border-[var(--line)] pb-5"><div className="label-caps terracotta mb-2">INGESTION / RAW INPUT</div><h1 className="text-4xl font-semibold tracking-tight">New sourcing intake</h1><p className="mt-2 text-lg ink-muted">Turn a messy RFQ, BOM, or technical note into structured sourcing objects.</p></div>
      <form onSubmit={submit} className="grid gap-0 border border-[var(--line)] bg-[var(--paper-bright)] lg:grid-cols-[.95fr_1.05fr]">
        <section className="border-b border-[var(--line-soft)] p-6 lg:border-b-0 lg:border-r lg:p-8">
          <div className="mb-4 flex items-end justify-between"><div><div className="label-caps ink-muted">SOURCE MATERIAL</div><h2 className="mt-2 text-2xl font-semibold">Input document</h2></div><span className="data-mono ink-muted">01 / 02</span></div>
          <div onDragOver={(e) => { e.preventDefault(); setDragOver(true); }} onDragLeave={() => setDragOver(false)} onDrop={handleDrop} onClick={() => inputRef.current?.click()} className={`mb-5 cursor-pointer border border-dashed p-5 transition-colors ${dragOver ? "border-[var(--terracotta)] bg-[var(--terracotta-light)]" : "border-[var(--line)] hover:border-[var(--terracotta)]"}`}><input ref={inputRef} type="file" className="hidden" accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,.txt" onChange={(e) => chooseFile(e.target.files?.[0])} /><div className="flex items-center gap-4"><div className="flex h-12 w-12 items-center justify-center border border-[var(--line)] text-2xl terracotta">↑</div><div>{file ? <><div className="font-semibold">{file.name}</div><div className="data-mono ink-muted">{(file.size / 1024).toFixed(1)} KB / CLICK TO CHANGE</div></> : <><div className="font-semibold">Drop RFQ / BOM here</div><div className="text-sm ink-muted">PDF, spreadsheet, document, CSV, or text</div></>}</div></div></div>
          <div className="mb-5 flex items-center gap-3"><span className="h-px flex-1 bg-[var(--line-soft)]" /><span className="label-caps ink-muted">OR PASTE TEXT</span><span className="h-px flex-1 bg-[var(--line-soft)]" /></div>
          <textarea value={textInput} onChange={(e) => setTextInput(e.target.value)} rows={10} placeholder="Paste RFQ specifications, BOM details, or technical notes here..." className="w-full resize-none border border-[var(--line)] bg-[var(--paper)] p-4 font-data text-sm outline-none focus:border-[var(--terracotta)]" />
          <div className="mt-4 border border-[var(--line-soft)] bg-[var(--paper-low)] p-4"><div className="label-caps ink-muted mb-2">SUPPORTED INPUTS</div><div className="data-mono ink-muted">RFQ / BOM / SPECIFICATION / QUANTITY / TARGET DATE</div></div>
        </section>
        <section className="p-6 lg:p-8"><div className="mb-4 flex items-end justify-between"><div><div className="label-caps terracotta">REQUEST OBJECT</div><h2 className="mt-2 text-2xl font-semibold">Identify the operation</h2></div><span className="data-mono ink-muted">02 / 02</span></div>
          <div className="space-y-5"><Field label="REQUEST TITLE" value={title} onChange={setTitle} placeholder="Aluminium components / Q4" /><div><label className="label-caps mb-2 block ink-muted">ADDITIONAL CONTEXT <span className="font-normal normal-case">(optional)</span></label><textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} placeholder="Delivery context, quality expectations, or internal notes..." className="w-full resize-none border border-[var(--line)] bg-[var(--paper)] p-3 font-data text-sm outline-none focus:border-[var(--terracotta)]" /></div><Field label="REQUIRED BY" value={requiredDate} onChange={setRequiredDate} placeholder="2026-10-15 or October 15, 2026" /></div>
          {submitting && <div className="mt-6 border border-[var(--line)] bg-[var(--paper-low)] p-5"><div className="label-caps terracotta mb-4">AI PROCESSING SEQUENCE</div><div className="space-y-3">{processingSteps.map((step, index) => <div key={step} className="flex items-center gap-3"><span className={`h-2 w-2 ${index === 0 ? "bg-[var(--terracotta)] animate-pulse" : "bg-[var(--line-soft)]"}`} /><span className={`data-mono ${index === 0 ? "terracotta" : "ink-muted"}`}>{step}</span></div>)}</div></div>}
          {error && <div role="alert" className="mt-6 border border-red-700 bg-red-50 p-4 text-sm text-red-800">{error}</div>}
          <div className="mt-8 flex flex-wrap items-center gap-4 border-t border-[var(--line-soft)] pt-6"><button disabled={submitting} className="label-caps border border-[var(--terracotta)] bg-[var(--terracotta)] px-6 py-3 text-white disabled:opacity-50">{submitting ? "PROCESSING..." : "PARSE & START SOURCING →"}</button><button type="button" onClick={() => router.back()} className="label-caps px-3 py-3 ink-muted">CANCEL</button></div>
        </section>
      </form>
    </div>
  </div>;
}
function Field({ label, value, onChange, placeholder }: { label: string; value: string; onChange: (value: string) => void; placeholder: string }) { return <div><label className="label-caps mb-2 block ink-muted">{label}</label><input value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} className="w-full border border-[var(--line)] bg-[var(--paper)] p-3 font-data text-sm outline-none focus:border-[var(--terracotta)]" /></div>; }
