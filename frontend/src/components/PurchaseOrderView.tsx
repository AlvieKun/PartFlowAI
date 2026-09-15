"use client";
import { PurchaseOrder } from "@/types";
import { api } from "@/lib/api";

export function PurchaseOrderView({ po, srId }: { po: PurchaseOrder; srId?: string }) {
  const exportCsv = () => {
    if (!srId) return;
    window.open(api.exportPoUrl(srId, po.id), "_blank");
  };
  return (
    <article className="border border-[var(--line)] bg-[var(--paper-bright)]">
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[var(--line-soft)] bg-[var(--paper-low)] p-5">
        <div>
          <div className="label-caps terracotta mb-2">ASSEMBLY OBJECT / DRAFT</div>
          <h4 className="text-2xl font-semibold">Purchase order</h4>
          <div className="data-mono mt-1 ink-muted">SUPPLIER / {po.supplier_name} · PO-{po.id.slice(0, 8).toUpperCase()}</div>
        </div>
        <span className="label-caps border border-[var(--lime-ink)] px-2 py-1 text-[var(--lime-ink)]">{po.status}</span>
      </header>
      <div className="p-5">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[var(--line)]">
              {["PART", "ITEM", "QTY", "UNIT PRICE", "TOTAL"].map((heading) => (
                <th key={heading} className="px-3 py-3 text-left label-caps ink-muted">{heading}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {po.items.map((item, index) => (
              <tr key={index} className="border-b border-[var(--line-soft)]">
                <td className="px-3 py-3 data-mono ink-muted">{item.part_number || "—"}</td>
                <td className="px-3 py-3 font-semibold">{item.item}</td>
                <td className="px-3 py-3 data-mono">{item.quantity.toLocaleString()}</td>
                <td className="px-3 py-3 data-mono">${item.unit_price.toFixed(2)}</td>
                <td className="px-3 py-3 data-mono">${item.total.toLocaleString("en-US", { minimumFractionDigits: 2 })}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid gap-5 border-t border-[var(--line-soft)] p-5 md:grid-cols-3">
        <div>
          <div className="label-caps ink-muted">SUBTOTAL</div>
          <div className="data-mono num mt-1 text-xl font-bold terracotta">{po.subtotal == null ? "—" : `$${po.subtotal.toLocaleString("en-US", { minimumFractionDigits: 2 })}`}</div>
        </div>
        <div>
          <div className="label-caps ink-muted">DELIVERY</div>
          <div className="data-mono mt-1">{po.delivery || "—"}</div>
        </div>
        <div>
          <div className="label-caps ink-muted">TERMS</div>
          <div className="data-mono mt-1">{po.terms || "—"}</div>
        </div>
      </div>
      <footer className="flex flex-wrap gap-3 border-t border-[var(--line-soft)] p-5">
        <button disabled className="label-caps border border-[var(--line-soft)] px-4 py-2 text-gray-500">EXPORT PDF / COMING LATER</button>
        {srId && (
          <button onClick={exportCsv} className="label-caps border border-[var(--line)] px-4 py-2 hover:border-[var(--terracotta)]">
            EXPORT CSV (ERP-READY)
          </button>
        )}
        <button onClick={() => window.print()} className="label-caps border border-[var(--line)] px-4 py-2">PRINT</button>
      </footer>
    </article>
  );
}
