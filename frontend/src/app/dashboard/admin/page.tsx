"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Plus } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useCurrency } from "@/lib/currency";
import CRMKanban from "@/components/dashboard/CRMKanban";
import AutomationCenter from "@/components/dashboard/AutomationCenter";
import { ErrorBanner, GlassCard, LoadingState, StatusBadge } from "@/components/ui/Primitives";

type Tab = "analytics" | "crm" | "automation" | "users" | "quotes" | "invoices" | "projects" | "audit";

export default function AdminDashboardPage() {
  const { user } = useAuth();
  const { formatAmount } = useCurrency();
  const [tab, setTab] = useState<Tab>("analytics");
  const [analytics, setAnalytics] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [quotes, setQuotes] = useState<any[]>([]);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [projects, setProjects] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [invForm, setInvForm] = useState({ client_id: "", title: "", subtotal: "25000", currency: "INR", payment_type: "milestone", tax_percent: "18" });

  const loadAll = async () => {
    setLoading(true);
    setError("");
    try {
      const [a, u, q, inv, p, l] = await Promise.all([
        apiFetch("/admin/analytics"),
        apiFetch("/admin/users"),
        apiFetch("/admin/quotations"),
        apiFetch("/payments/invoices"),
        apiFetch("/admin/projects"),
        apiFetch("/admin/audit-logs?limit=50"),
      ]);
      setAnalytics(a);
      setUsers(u);
      setQuotes(q);
      setInvoices(inv);
      setProjects(p);
      setLogs(l);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user?.role === "super_admin") loadAll();
  }, [user]);

  if (user?.role !== "super_admin") {
    return <ErrorBanner message="Super Admin access required." />;
  }

  const approveQuote = async (id: number) => {
    await apiFetch(`/admin/quotations/${id}/approve`, { method: "POST" });
    loadAll();
  };

  const createInvoice = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/payments/invoices", {
        method: "POST",
        body: JSON.stringify({
          client_id: Number(invForm.client_id),
          title: invForm.title,
          subtotal: Number(invForm.subtotal),
          currency: invForm.currency,
          payment_type: invForm.payment_type,
          tax_percent: Number(invForm.tax_percent),
        }),
      });
      setInvForm({ ...invForm, title: "" });
      loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const tabs: { id: Tab; label: string }[] = [
    { id: "analytics", label: "Analytics & Integrations" },
    { id: "crm", label: "CRM Kanban" },
    { id: "automation", label: "Automation Center (n8n)" },
    { id: "quotes", label: `Quote Approvals (${quotes.filter((q) => q.status === "draft_estimate").length})` },
    { id: "invoices", label: "Invoices & Billing" },
    { id: "projects", label: "Projects" },
    { id: "users", label: "Users & Roles" },
    { id: "audit", label: "Audit Logs" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-2">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
              tab === t.id ? "bg-gradient-to-r from-cyan-500 to-violet-600 text-white" : "glass opacity-80 hover:opacity-100"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <ErrorBanner message={error} />
      {loading && <LoadingState />}

      {!loading && tab === "analytics" && analytics && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <GlassCard>
              <div className="text-xs opacity-65">Verified Revenue (INR)</div>
              <div className="mt-1 font-display text-2xl font-bold text-emerald-400">{formatAmount(analytics.revenue.verified_inr, "INR")}</div>
            </GlassCard>
            <GlassCard>
              <div className="text-xs opacity-65">Verified Revenue (USD)</div>
              <div className="mt-1 font-display text-2xl font-bold text-emerald-400">{formatAmount(analytics.revenue.verified_usd, "USD")}</div>
            </GlassCard>
            <GlassCard>
              <div className="text-xs opacity-65">Total CRM Leads / Conversion</div>
              <div className="mt-1 font-display text-2xl font-bold text-electric">{analytics.leads.total} · {analytics.leads.conversion_rate_percent}%</div>
            </GlassCard>
            <GlassCard>
              <div className="text-xs opacity-65">Active Projects / Tickets</div>
              <div className="mt-1 font-display text-2xl font-bold">{analytics.projects.active} / {analytics.operations.open_tickets}</div>
            </GlassCard>
          </div>

          <GlassCard>
            <h2 className="mb-4 font-display text-lg font-bold">External Integration Readiness (Honest Live Check)</h2>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-xs">
              {Object.entries(analytics.integrations || {}).map(([name, info]: [string, any]) => (
                <div key={name} className="flex items-center justify-between rounded-xl border border-slate-500/20 p-3">
                  <div>
                    <div className="font-semibold capitalize">{name.replace(/_/g, " ")}</div>
                    {info.required_env && !info.configured && (
                      <div className="text-[10px] opacity-60">{info.required_env.join(", ")}</div>
                    )}
                  </div>
                  <StatusBadge status={info.configured || info.link_configured ? "active" : "unconfigured"} />
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      )}

      {!loading && tab === "crm" && <CRMKanban isAdmin />}
      {!loading && tab === "automation" && <AutomationCenter />}

      {!loading && tab === "quotes" && (
        <GlassCard>
          <h2 className="mb-4 font-display text-lg font-bold">Quotation Approval Queue</h2>
          <div className="space-y-3">
            {quotes.map((q) => (
              <div key={q.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-500/20 p-4 text-sm">
                <div>
                  <div className="font-semibold">{q.quote_number} — {q.title}</div>
                  <div className="text-xs opacity-70">AI Estimated: {q.is_ai_estimated ? "Yes" : "No"} · Currency: {q.currency}</div>
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge status={q.status} />
                  {q.status === "draft_estimate" && (
                    <button type="button" onClick={() => approveQuote(q.id)} className="btn-primary !py-1.5 !px-3 !text-xs">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Approve as Final Offer
                    </button>
                  )}
                </div>
              </div>
            ))}
            {quotes.length === 0 && <p className="text-xs opacity-65">No quotations submitted yet.</p>}
          </div>
        </GlassCard>
      )}

      {!loading && tab === "invoices" && (
        <div className="space-y-6">
          <GlassCard>
            <h2 className="mb-3 font-display text-lg font-bold">Create Invoice</h2>
            <form onSubmit={createInvoice} className="grid gap-3 sm:grid-cols-6">
              <select required className="input-field" value={invForm.client_id} onChange={(e) => setInvForm({ ...invForm, client_id: e.target.value })}>
                <option value="" className="text-black">Select Client...</option>
                {users.filter((u) => u.role === "client").map((c) => (
                  <option key={c.id} value={c.id} className="text-black">{c.full_name} ({c.email})</option>
                ))}
              </select>
              <input required placeholder="Invoice Title" className="input-field sm:col-span-2" value={invForm.title} onChange={(e) => setInvForm({ ...invForm, title: e.target.value })} />
              <input required type="number" placeholder="Subtotal" className="input-field" value={invForm.subtotal} onChange={(e) => setInvForm({ ...invForm, subtotal: e.target.value })} />
              <select className="input-field" value={invForm.currency} onChange={(e) => setInvForm({ ...invForm, currency: e.target.value })}>
                <option value="INR" className="text-black">INR</option>
                <option value="USD" className="text-black">USD</option>
              </select>
              <button type="submit" className="btn-primary"><Plus className="h-4 w-4" /> Create</button>
            </form>
          </GlassCard>
          <GlassCard>
            <h2 className="mb-3 font-display text-lg font-bold">All Invoices ({invoices.length})</h2>
            <div className="space-y-2 text-xs">
              {invoices.map((i) => (
                <div key={i.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-500/20 p-3">
                  <span className="font-mono font-semibold">{i.invoice_number}</span>
                  <span>{i.title}</span>
                  <span className="font-bold text-electric">{formatAmount(i.total_amount, i.currency)}</span>
                  <StatusBadge status={i.status} />
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      )}

      {!loading && tab === "projects" && (
        <GlassCard>
          <h2 className="mb-3 font-display text-lg font-bold">Projects ({projects.length})</h2>
          <div className="space-y-2 text-sm">
            {projects.map((p) => (
              <div key={p.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-500/20 p-3">
                <span className="font-semibold">{p.title}</span>
                <span className="text-xs opacity-70">{p.progress_percent}%</span>
                <StatusBadge status={p.status} />
              </div>
            ))}
            {projects.length === 0 && <p className="text-xs opacity-65">No projects created yet.</p>}
          </div>
        </GlassCard>
      )}

      {!loading && tab === "users" && (
        <GlassCard>
          <h2 className="mb-3 font-display text-lg font-bold">Users & Roles ({users.length})</h2>
          <div className="overflow-x-auto text-xs">
            <table className="w-full text-left">
              <thead className="border-b border-slate-500/20 opacity-65">
                <tr><th className="py-2">Name</th><th className="py-2">Email</th><th className="py-2">Role</th><th className="py-2">Status</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-500/10">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2.5 font-medium">{u.full_name}</td>
                    <td className="py-2.5 opacity-75">{u.email}</td>
                    <td className="py-2.5 capitalize">{u.role.replace("_", " ")}</td>
                    <td className="py-2.5"><StatusBadge status={u.is_active ? "active" : "paused"} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </GlassCard>
      )}

      {!loading && tab === "audit" && (
        <GlassCard>
          <h2 className="mb-3 font-display text-lg font-bold">Security Audit Logs</h2>
          <div className="space-y-2 text-xs font-mono">
            {logs.map((l) => (
              <div key={l.id} className="flex flex-wrap justify-between gap-2 rounded-lg border border-slate-500/15 p-2.5">
                <span className="text-electric">{l.action}</span>
                <span className="opacity-70">{l.entity_type} #{l.entity_id || "-"}</span>
                <span className="opacity-55">{l.created_at}</span>
              </div>
            ))}
          </div>
        </GlassCard>
      )}
    </div>
  );
}
