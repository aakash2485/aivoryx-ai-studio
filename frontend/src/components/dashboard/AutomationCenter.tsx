"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Play, RotateCcw } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, LoadingState, StatusBadge } from "@/components/ui/Primitives";

export default function AutomationCenter() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const res = await apiFetch("/automation/center");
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

  const toggleWorkflow = async (id: number, field: "is_enabled" | "requires_approval", value: boolean) => {
    await apiFetch(`/automation/workflows/${id}`, { method: "PATCH", body: JSON.stringify({ [field]: value }) });
    load();
  };

  const trigger = async (id: number) => {
    await apiFetch(`/automation/workflows/${id}/trigger`, { method: "POST", body: JSON.stringify({ payload: { source: "admin_manual" } }) });
    load();
  };

  const retry = async (execId: number) => {
    await apiFetch(`/automation/executions/${execId}/retry`, { method: "POST" });
    load();
  };

  const approve = async (execId: number) => {
    await apiFetch(`/automation/executions/${execId}/approve`, { method: "POST" });
    load();
  };

  if (loading) return <LoadingState label="Loading Automation Center..." />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <GlassCard className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="font-display text-lg font-bold">n8n Integration Status</h3>
          <p className="text-xs opacity-70">HMAC-SHA256 signed webhooks with consent checks and human approval queues.</p>
        </div>
        <StatusBadge status={data.n8n_status.configured ? "active" : "unconfigured"} />
      </GlassCard>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {data.workflows.map((wf: any) => (
          <GlassCard key={wf.id} className="!p-4 flex flex-col justify-between gap-3">
            <div>
              <div className="flex items-start justify-between gap-2">
                <h4 className="font-semibold text-sm">{wf.name}</h4>
                <StatusBadge status={wf.is_enabled ? "active" : "paused"} />
              </div>
              <p className="mt-1 text-xs opacity-70">{wf.description}</p>
              <div className="mt-2 font-mono text-[10px] opacity-60">event: {wf.trigger_event}</div>
            </div>
            <div className="flex flex-wrap items-center gap-2 border-t border-slate-500/15 pt-3 text-[11px]">
              <button
                type="button"
                onClick={() => toggleWorkflow(wf.id, "is_enabled", !wf.is_enabled)}
                className="rounded-lg border border-slate-500/25 px-2.5 py-1 hover:border-cyan-400"
              >
                {wf.is_enabled ? "Disable" : "Enable"}
              </button>
              <button
                type="button"
                onClick={() => toggleWorkflow(wf.id, "requires_approval", !wf.requires_approval)}
                className="rounded-lg border border-slate-500/25 px-2.5 py-1 hover:border-cyan-400"
              >
                Approval: {wf.requires_approval ? "On" : "Off"}
              </button>
              <button
                type="button"
                onClick={() => trigger(wf.id)}
                className="ml-auto inline-flex items-center gap-1 rounded-lg bg-cyan-500/15 px-2.5 py-1 font-semibold text-electric hover:bg-cyan-500/25"
              >
                <Play className="h-3 w-3" /> Test
              </button>
            </div>
          </GlassCard>
        ))}
      </div>

      <GlassCard>
        <h3 className="mb-3 font-display text-lg font-bold">Execution Logs & Approval Queue ({data.executions.length})</h3>
        {data.executions.length === 0 ? (
          <p className="text-xs opacity-65">No workflow executions recorded yet. Click Test on any workflow above.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-500/20 opacity-65">
                <tr>
                  <th className="py-2 pr-3">ID</th>
                  <th className="py-2 pr-3">Workflow</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Message / Error</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-500/10">
                {data.executions.map((ex: any) => (
                  <tr key={ex.id}>
                    <td className="py-2.5 pr-3 font-mono">#{ex.id}</td>
                    <td className="py-2.5 pr-3">{ex.workflow_id}</td>
                    <td className="py-2.5 pr-3"><StatusBadge status={ex.status} /></td>
                    <td className="py-2.5 pr-3 max-w-xs truncate opacity-75">{ex.error_message || ex.response_body || "—"}</td>
                    <td className="py-2.5 text-right space-x-2 whitespace-nowrap">
                      {ex.status === "pending_approval" && (
                        <button type="button" onClick={() => approve(ex.id)} className="inline-flex items-center gap-1 text-emerald-400 hover:underline">
                          <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                        </button>
                      )}
                      {["failed", "unconfigured"].includes(ex.status) && (
                        <button type="button" onClick={() => retry(ex.id)} className="inline-flex items-center gap-1 text-electric hover:underline">
                          <RotateCcw className="h-3.5 w-3.5" /> Retry
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </GlassCard>
    </div>
  );
}
