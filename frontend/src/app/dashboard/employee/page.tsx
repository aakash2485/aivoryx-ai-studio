"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ErrorBanner, GlassCard, LoadingState, StatusBadge } from "@/components/ui/Primitives";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export default function EmployeeDashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [report, setReport] = useState({ summary: "", completed_tasks: "", blockers: "", hours_logged: 8 });
  const [timeForm, setTimeForm] = useState({ hours: 2, description: "" });
  const [slots, setSlots] = useState(
    DAYS.map((_, idx) => ({
      day_of_week: idx,
      is_available: idx < 6,
      start_time: "09:00",
      end_time: "18:00",
      break_start: "13:00",
      break_end: "14:00",
      shift_label: idx === 5 ? "Weekend Shift" : "Standard",
      timezone: "Asia/Kolkata",
      slot_durations: [15, 30, 60],
    }))
  );

  const load = async () => {
    try {
      const res = await apiFetch("/employee/overview");
      setData(res);
      if (res.availability?.length) setSlots(res.availability);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user?.role === "employee" || user?.role === "super_admin") load();
  }, [user]);

  if (user?.role !== "employee" && user?.role !== "super_admin") {
    return <ErrorBanner message="Employee or Admin role required." />;
  }

  const updateTask = async (id: number, status: string) => {
    await apiFetch(`/employee/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
    load();
  };

  const submitReport = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/employee/daily-reports", { method: "POST", body: JSON.stringify(report) });
    setReport({ summary: "", completed_tasks: "", blockers: "", hours_logged: 8 });
    setNotice("Daily report submitted.");
    load();
  };

  const submitTime = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/employee/time-logs", { method: "POST", body: JSON.stringify(timeForm) });
    setTimeForm({ hours: 2, description: "" });
    setNotice("Working hours logged.");
    load();
  };

  const saveAvailability = async () => {
    await apiFetch("/employee/availability", { method: "PUT", body: JSON.stringify(slots) });
    setNotice("Flexible availability schedule saved.");
    load();
  };

  if (loading) return <LoadingState />;

  return (
    <div className="space-y-6">
      <ErrorBanner message={error} />
      {notice && <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">{notice}</div>}

      <div className="grid gap-4 sm:grid-cols-3">
        <GlassCard><div className="text-xs opacity-65">Assigned Tasks</div><div className="font-display text-2xl font-bold text-electric">{data?.tasks?.length || 0}</div></GlassCard>
        <GlassCard><div className="text-xs opacity-65">Assigned Projects</div><div className="font-display text-2xl font-bold">{data?.projects?.length || 0}</div></GlassCard>
        <GlassCard><div className="text-xs opacity-65">Total Logged Hours</div><div className="font-display text-2xl font-bold text-emerald-400">{data?.total_hours_logged || 0}h</div></GlassCard>
      </div>

      <GlassCard>
        <h2 className="mb-3 font-display text-lg font-bold">My Tasks</h2>
        <div className="space-y-2 text-sm">
          {data?.tasks?.map((t: any) => (
            <div key={t.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-500/20 p-3">
              <div>
                <div className="font-semibold">{t.title}</div>
                <div className="text-xs opacity-65">Due: {t.due_date || "TBD"} · Priority: {t.priority}</div>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge status={t.status} />
                <select value={t.status} onChange={(e) => updateTask(t.id, e.target.value)} className="rounded-lg border border-slate-500/25 bg-transparent px-2 py-1 text-xs">
                  {["todo", "in_progress", "review", "done"].map((s) => <option key={s} value={s} className="text-black">{s}</option>)}
                </select>
              </div>
            </div>
          ))}
          {(!data?.tasks || data.tasks.length === 0) && <p className="text-xs opacity-65">No tasks assigned yet.</p>}
        </div>
      </GlassCard>

      <div className="grid gap-6 lg:grid-cols-2">
        <GlassCard>
          <h2 className="mb-3 font-display text-lg font-bold">Submit Daily Report</h2>
          <form onSubmit={submitReport} className="space-y-3">
            <textarea required rows={3} placeholder="Summary of today's progress..." className="input-field" value={report.summary} onChange={(e) => setReport({ ...report, summary: e.target.value })} />
            <input placeholder="Completed tasks" className="input-field" value={report.completed_tasks} onChange={(e) => setReport({ ...report, completed_tasks: e.target.value })} />
            <input type="number" step="0.5" placeholder="Hours worked" className="input-field" value={report.hours_logged} onChange={(e) => setReport({ ...report, hours_logged: Number(e.target.value) })} />
            <button type="submit" className="btn-primary">Submit Report</button>
          </form>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-3 font-display text-lg font-bold">Log Working Hours</h2>
          <form onSubmit={submitTime} className="space-y-3">
            <input required type="number" step="0.25" placeholder="Hours" className="input-field" value={timeForm.hours} onChange={(e) => setTimeForm({ ...timeForm, hours: Number(e.target.value) })} />
            <input required placeholder="Work description" className="input-field" value={timeForm.description} onChange={(e) => setTimeForm({ ...timeForm, description: e.target.value })} />
            <button type="submit" className="btn-primary">Add Time Log</button>
          </form>
        </GlassCard>
      </div>

      <GlassCard>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-display text-lg font-bold">Flexible Availability & Break Schedule</h2>
          <button type="button" onClick={saveAvailability} className="btn-primary !py-2 !px-4 !text-xs">Save Schedule</button>
        </div>
        <div className="space-y-2 text-xs">
          {slots.map((s, idx) => (
            <div key={s.day_of_week} className="grid items-center gap-2 rounded-xl border border-slate-500/20 p-3 sm:grid-cols-6">
              <label className="flex items-center gap-2 font-semibold">
                <input
                  type="checkbox"
                  checked={s.is_available}
                  onChange={(e) => setSlots(slots.map((item, i) => (i === idx ? { ...item, is_available: e.target.checked } : item)))}
                />
                {DAYS[s.day_of_week]}
              </label>
              <input type="time" className="input-field !py-1.5" value={s.start_time} onChange={(e) => setSlots(slots.map((item, i) => (i === idx ? { ...item, start_time: e.target.value } : item)))} />
              <input type="time" className="input-field !py-1.5" value={s.end_time} onChange={(e) => setSlots(slots.map((item, i) => (i === idx ? { ...item, end_time: e.target.value } : item)))} />
              <input type="time" className="input-field !py-1.5" value={s.break_start || ""} onChange={(e) => setSlots(slots.map((item, i) => (i === idx ? { ...item, break_start: e.target.value } : item)))} />
              <input type="time" className="input-field !py-1.5" value={s.break_end || ""} onChange={(e) => setSlots(slots.map((item, i) => (i === idx ? { ...item, break_end: e.target.value } : item)))} />
              <input className="input-field !py-1.5" value={s.shift_label} onChange={(e) => setSlots(slots.map((item, i) => (i === idx ? { ...item, shift_label: e.target.value } : item)))} />
            </div>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
