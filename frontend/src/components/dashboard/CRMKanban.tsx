"use client";

import React, { useEffect, useState } from "react";
import { Download, Plus, Upload } from "lucide-react";
import { API_BASE, apiFetch, getStoredToken } from "@/lib/api";
import type { Lead } from "@/types";
import { ErrorBanner, GlassCard, StatusBadge } from "@/components/ui/Primitives";

const STAGES = [
  "new_lead",
  "contacted",
  "qualified",
  "meeting_booked",
  "proposal_sent",
  "negotiation",
  "won",
  "lost",
];

export default function CRMKanban({ isAdmin }: { isAdmin: boolean }) {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [newLead, setNewLead] = useState({ name: "", email: "", company: "", service_interest: "AI Automation Systems" });
  const [showAdd, setShowAdd] = useState(false);

  const load = async () => {
    try {
      const data = await apiFetch<Lead[]>(`/crm/leads${search ? `?search=${encodeURIComponent(search)}` : ""}`);
      setLeads(data);
    } catch (err: any) {
      setError(err.message);
    }
  };

  useEffect(() => {
    load();
  }, [search]);

  const moveStage = async (id: number, stage: string) => {
    try {
      await apiFetch(`/crm/leads/${id}`, { method: "PATCH", body: JSON.stringify({ stage }) });
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const createLead = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/crm/leads", { method: "POST", body: JSON.stringify(newLead) });
      setNewLead({ name: "", email: "", company: "", service_interest: "AI Automation Systems" });
      setShowAdd(false);
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const importCsv = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      await apiFetch("/crm/leads/import-csv", { method: "POST", body: fd });
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const exportCsv = async () => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/crm/leads/export-csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) return setError("Unable to export CSV.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "aivoryx_leads.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <input
          placeholder="Search leads by name, email, company..."
          className="input-field max-w-xs"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => setShowAdd((v) => !v)} className="btn-primary !py-2 !px-3 !text-xs">
            <Plus className="h-3.5 w-3.5" /> Add Lead
          </button>
          <label className="btn-secondary cursor-pointer !py-2 !px-3 !text-xs">
            <Upload className="h-3.5 w-3.5" /> Import CSV
            <input type="file" accept=".csv" className="hidden" onChange={importCsv} />
          </label>
          {isAdmin && (
            <button type="button" onClick={exportCsv} className="btn-secondary !py-2 !px-3 !text-xs">
              <Download className="h-3.5 w-3.5" /> Export CSV
            </button>
          )}
        </div>
      </div>

      <ErrorBanner message={error} />

      {showAdd && (
        <GlassCard className="!p-4">
          <form onSubmit={createLead} className="grid gap-3 sm:grid-cols-4">
            <input required placeholder="Name" className="input-field" value={newLead.name} onChange={(e) => setNewLead({ ...newLead, name: e.target.value })} />
            <input required type="email" placeholder="Email" className="input-field" value={newLead.email} onChange={(e) => setNewLead({ ...newLead, email: e.target.value })} />
            <input placeholder="Company" className="input-field" value={newLead.company} onChange={(e) => setNewLead({ ...newLead, company: e.target.value })} />
            <button type="submit" className="btn-primary">Save Lead</button>
          </form>
        </GlassCard>
      )}

      <div className="flex gap-3 overflow-x-auto pb-4">
        {STAGES.map((stage) => {
          const stageLeads = leads.filter((l) => l.stage === stage);
          return (
            <div key={stage} className="glass min-w-[260px] flex-1 rounded-xl p-3 space-y-2.5">
              <div className="flex items-center justify-between border-b border-slate-500/15 pb-2">
                <span className="text-xs font-bold uppercase tracking-wider text-electric">
                  {stage.replace(/_/g, " ")}
                </span>
                <span className="rounded-full bg-white/10 px-2 py-0.5 text-[10px] font-semibold">
                  {stageLeads.length}
                </span>
              </div>
              {stageLeads.length === 0 ? (
                <p className="py-4 text-center text-[11px] opacity-45">Empty</p>
              ) : (
                stageLeads.map((l) => (
                  <div key={l.id} className="rounded-xl border border-slate-500/20 bg-white/5 p-3 space-y-1.5 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <div className="font-semibold">{l.name}</div>
                      <span className="font-mono text-[10px] text-cyan-400">★{l.lead_score}</span>
                    </div>
                    <div className="opacity-70 truncate">{l.email}</div>
                    {l.company && <div className="opacity-60">{l.company}</div>}
                    <div className="flex flex-wrap gap-1 pt-1">
                      {l.is_duplicate_flagged && <StatusBadge status="pending" />}
                      {l.marketing_consent && (
                        <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 text-[9px] text-emerald-400">Opt-in</span>
                      )}
                    </div>
                    <select
                      aria-label={`Move ${l.name} stage`}
                      value={l.stage}
                      onChange={(e) => moveStage(l.id, e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-500/25 bg-transparent px-2 py-1 text-[11px]"
                    >
                      {STAGES.map((st) => (
                        <option key={st} value={st} className="text-black">
                          {st.replace(/_/g, " ")}
                        </option>
                      ))}
                    </select>
                  </div>
                ))
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
