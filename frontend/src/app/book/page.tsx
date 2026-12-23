"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Calendar, CheckCircle2, Clock, Globe } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, LoadingState, PageHeader, StatusBadge } from "@/components/ui/Primitives";

const TIMEZONES = [
  "Asia/Kolkata", "UTC", "America/New_York", "America/Los_Angeles",
  "Europe/London", "Europe/Berlin", "Asia/Dubai", "Asia/Singapore", "Australia/Sydney",
];

function tomorrowISO() {
  const d = new Date(Date.now() + 86400000 * 2);
  if (d.getDay() === 0) d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
}

function BookingInner() {
  const params = useSearchParams();
  const [date, setDate] = useState(tomorrowISO());
  const [duration, setDuration] = useState(30);
  const [tz, setTz] = useState("Asia/Kolkata");
  const [slots, setSlots] = useState<{ start_time_utc: string; display_label: string }[]>([]);
  const [selectedSlot, setSelectedSlot] = useState("");
  const [calConfigured, setCalConfigured] = useState(false);
  const [loadingSlots, setLoadingSlots] = useState(false);
  const [form, setForm] = useState({
    attendee_name: "", attendee_email: "", attendee_phone: "", company: "",
    service_topic: params.get("topic") || "AI Strategy & Discovery Call", notes: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [confirmation, setConfirmation] = useState<any>(null);

  const loadSlots = async () => {
    setLoadingSlots(true);
    setSelectedSlot("");
    setError("");
    try {
      const res = await apiFetch(`/booking/slots?target_date=${date}&duration=${duration}&tz=${encodeURIComponent(tz)}`, {}, false);
      setSlots(res.slots || []);
      setCalConfigured(Boolean(res.google_calendar_configured));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoadingSlots(false);
    }
  };

  useEffect(() => {
    loadSlots();
  }, [date, duration, tz]);

  const book = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSlot) {
      setError("Please select an available time slot.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      const res = await apiFetch("/booking/appointments", {
        method: "POST",
        body: JSON.stringify({ ...form, duration_minutes: duration, start_time_utc: selectedSlot, attendee_timezone: tz }),
      });
      setConfirmation(res);
      loadSlots();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid gap-8 lg:grid-cols-12">
      <GlassCard className="lg:col-span-5 space-y-5">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-lg font-bold">1. Choose Slot</h2>
          <StatusBadge status={calConfigured ? "synced" : "unconfigured"} />
        </div>
        <div className="grid gap-3">
          <div>
            <label className="mb-1 flex items-center gap-1.5 text-xs opacity-75"><Calendar className="h-3.5 w-3.5" /> Date</label>
            <input type="date" className="input-field" value={date} onChange={(e) => setDate(e.target.value)} />
          </div>
          <div>
            <label className="mb-1 flex items-center gap-1.5 text-xs opacity-75"><Clock className="h-3.5 w-3.5" /> Duration</label>
            <div className="grid grid-cols-3 gap-2">
              {[15, 30, 60].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDuration(d)}
                  className={`rounded-lg py-2 text-xs font-semibold ${duration === d ? "bg-gradient-to-r from-cyan-500 to-violet-600 text-white" : "border border-slate-500/20"}`}
                >
                  {d} min
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="mb-1 flex items-center gap-1.5 text-xs opacity-75"><Globe className="h-3.5 w-3.5" /> Your Timezone</label>
            <select className="input-field" value={tz} onChange={(e) => setTz(e.target.value)}>
              {TIMEZONES.map((z) => <option key={z} value={z} className="text-black">{z}</option>)}
            </select>
          </div>
        </div>

        <div>
          <div className="mb-2 text-xs opacity-75">Available Slots ({slots.length})</div>
          {loadingSlots ? (
            <LoadingState label="Checking availability..." />
          ) : slots.length === 0 ? (
            <p className="rounded-xl border border-slate-500/20 p-4 text-xs opacity-70">No slots available on this date (weekend/holiday or fully booked). Pick another date.</p>
          ) : (
            <div className="grid max-h-[260px] grid-cols-2 gap-2 overflow-y-auto pr-1">
              {slots.map((s) => (
                <button
                  key={s.start_time_utc}
                  type="button"
                  onClick={() => setSelectedSlot(s.start_time_utc)}
                  className={`rounded-lg border px-2 py-2 text-xs font-medium transition ${
                    selectedSlot === s.start_time_utc ? "border-cyan-400 bg-cyan-500/20 text-electric" : "border-slate-500/20 hover:border-cyan-400/50"
                  }`}
                >
                  {s.display_label}
                </button>
              ))}
            </div>
          )}
        </div>
      </GlassCard>

      <GlassCard className="lg:col-span-7 p-8">
        {confirmation ? (
          <div className="py-10 text-center space-y-3">
            <CheckCircle2 className="mx-auto h-12 w-12 text-emerald-400" />
            <h2 className="font-display text-2xl font-bold">Meeting Confirmed (#{confirmation.id})</h2>
            <p className="text-sm opacity-80">{confirmation.duration_minutes} minutes · {confirmation.start_time_utc}</p>
            <p className="mx-auto max-w-md text-xs opacity-65">{confirmation.note}</p>
            <button type="button" onClick={() => setConfirmation(null)} className="btn-secondary mt-3">Book Another Meeting</button>
          </div>
        ) : (
          <form onSubmit={book} className="space-y-4">
            <h2 className="font-display text-lg font-bold">2. Attendee Details</h2>
            <ErrorBanner message={error} />
            <div className="grid gap-4 sm:grid-cols-2">
              <input required placeholder="Full Name *" className="input-field" value={form.attendee_name} onChange={(e) => setForm({ ...form, attendee_name: e.target.value })} />
              <input required type="email" placeholder="Work Email *" className="input-field" value={form.attendee_email} onChange={(e) => setForm({ ...form, attendee_email: e.target.value })} />
              <input placeholder="Phone / WhatsApp" className="input-field" value={form.attendee_phone} onChange={(e) => setForm({ ...form, attendee_phone: e.target.value })} />
              <input placeholder="Company" className="input-field" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} />
            </div>
            <input required placeholder="Meeting Topic" className="input-field" value={form.service_topic} onChange={(e) => setForm({ ...form, service_topic: e.target.value })} />
            <textarea rows={3} placeholder="Agenda or goals for this call..." className="input-field" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
            <button type="submit" disabled={submitting} className="btn-primary w-full !py-3">
              {submitting ? "Confirming..." : "Confirm Meeting Reservation"}
            </button>
          </form>
        )}
      </GlassCard>
    </div>
  );
}

export default function BookPage() {
  return (
    <div className="section-container py-16">
      <PageHeader
        eyebrow="Flexible International Scheduling"
        title="Book a Strategy Call"
        subtitle="Real-time availability respecting custom shifts, break times, weekends, holidays, and strict double-booking prevention."
      />
      <Suspense fallback={<LoadingState />}><BookingInner /></Suspense>
    </div>
  );
}
