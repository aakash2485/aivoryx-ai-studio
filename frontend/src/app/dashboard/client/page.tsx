"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Upload } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useCurrency } from "@/lib/currency";
import { EmptyState, ErrorBanner, GlassCard, LoadingState, StatusBadge } from "@/components/ui/Primitives";

export default function ClientDashboardPage() {
  const { formatAmount } = useCurrency();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [quoteTitle, setQuoteTitle] = useState("");
  const [ticket, setTicket] = useState({ subject: "", description: "", priority: "medium" });
  const [docTitle, setDocTitle] = useState("");
  const [notice, setNotice] = useState("");

  const load = async () => {
    try {
      const res = await apiFetch("/client/overview");
      setData(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const requestQuote = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/client/quotations/request", { method: "POST", body: JSON.stringify({ title: quoteTitle }) });
    setQuoteTitle("");
    setNotice("Quotation request submitted as draft pending Admin review.");
    load();
  };

  const raiseTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/client/tickets", { method: "POST", body: JSON.stringify(ticket) });
    setTicket({ subject: "", description: "", priority: "medium" });
    setNotice("Support ticket created.");
    load();
  };

  const uploadDoc = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("title", docTitle || file.name);
    fd.append("file", file);
    try {
      await apiFetch("/client/documents", { method: "POST", body: fd });
      setDocTitle("");
      setNotice("Document uploaded securely.");
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <ErrorBanner message={error} />
      {notice && <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">{notice}</div>}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
            {Object.entries(data.counts).map(([k, v]: [string, any]) => (
              <GlassCard key={k} className="!p-4">
                <div className="text-[11px] opacity-65 capitalize">{k.replace(/_/g, " ")}</div>
                <div className="mt-1 font-display text-2xl font-bold text-electric">{v}</div>
              </GlassCard>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <GlassCard>
              <h2 className="mb-3 font-display text-lg font-bold">Request Quotation</h2>
              <form onSubmit={requestQuote} className="flex gap-2">
                <input required placeholder="Describe project or service..." className="input-field" value={quoteTitle} onChange={(e) => setQuoteTitle(e.target.value)} />
                <button type="submit" className="btn-primary shrink-0">Request</button>
              </form>
              <div className="mt-4 space-y-2 text-xs">
                {data.quotations.map((q: any) => (
                  <div key={q.id} className="flex items-center justify-between rounded-lg border border-slate-500/20 p-2.5">
                    <span>{q.quote_number} — {q.title}</span>
                    <StatusBadge status={q.status} />
                  </div>
                ))}
              </div>
            </GlassCard>

            <GlassCard>
              <h2 className="mb-3 font-display text-lg font-bold">Raise Support Ticket</h2>
              <form onSubmit={raiseTicket} className="space-y-2.5">
                <input required placeholder="Subject" className="input-field" value={ticket.subject} onChange={(e) => setTicket({ ...ticket, subject: e.target.value })} />
                <textarea required rows={2} placeholder="Issue details..." className="input-field" value={ticket.description} onChange={(e) => setTicket({ ...ticket, description: e.target.value })} />
                <button type="submit" className="btn-primary">Submit Ticket</button>
              </form>
            </GlassCard>
          </div>

          <GlassCard>
            <h2 className="mb-3 font-display text-lg font-bold">Invoices & Payments</h2>
            {data.invoices.length === 0 ? (
              <EmptyState title="No invoices yet" description="Approved quotations and milestone invoices will appear here." />
            ) : (
              <div className="space-y-2.5 text-sm">
                {data.invoices.map((inv: any) => (
                  <div key={inv.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-500/20 p-3.5">
                    <div>
                      <div className="font-semibold">{inv.invoice_number} — {inv.title}</div>
                      <div className="text-xs opacity-65">{formatAmount(inv.total_amount, inv.currency)} · {inv.payment_type}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={inv.status} />
                      {inv.status !== "paid" && (
                        <Link href="/contact" className="btn-secondary !py-1 !px-3 !text-xs">
                          Manual / Offline Payment — Contact team
                        </Link>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </GlassCard>

          <div className="grid gap-6 lg:grid-cols-2">
            <GlassCard>
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display text-lg font-bold">Documents</h2>
                <label className="btn-secondary cursor-pointer !py-1.5 !px-3 !text-xs">
                  <Upload className="h-3.5 w-3.5" /> Upload
                  <input type="file" className="hidden" onChange={uploadDoc} />
                </label>
              </div>
              <input placeholder="Optional document title before upload..." className="input-field mb-3" value={docTitle} onChange={(e) => setDocTitle(e.target.value)} />
              <div className="space-y-2 text-xs">
                {data.documents.map((d: any) => (
                  <div key={d.id} className="flex justify-between rounded-lg border border-slate-500/15 p-2.5">
                    <span>{d.title}</span>
                    <span className="opacity-60">{d.storage_provider}</span>
                  </div>
                ))}
              </div>
            </GlassCard>

            <GlassCard>
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display text-lg font-bold">Upcoming Meetings</h2>
                <Link href="/book" className="btn-primary !py-1.5 !px-3 !text-xs">Book New</Link>
              </div>
              <div className="space-y-2 text-xs">
                {data.meetings.map((m: any) => (
                  <div key={m.id} className="flex items-center justify-between rounded-lg border border-slate-500/15 p-2.5">
                    <div>
                      <div className="font-semibold">{m.service_topic}</div>
                      <div className="opacity-65">{m.start_time_utc} ({m.duration_minutes}m)</div>
                    </div>
                    <StatusBadge status={m.status} />
                  </div>
                ))}
              </div>
            </GlassCard>
          </div>
        </>
      )}
    </div>
  );
}
