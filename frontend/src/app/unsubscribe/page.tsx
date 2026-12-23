"use client";

import React, { useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, PageHeader } from "@/components/ui/Primitives";

export default function UnsubscribePage() {
  const [email, setEmail] = useState("");
  const [reason, setReason] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/public/consent/unsubscribe", {
        method: "POST",
        body: JSON.stringify({ email, reason, unsubscribed_all: true }),
      }, false);
      setDone(true);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="section-container max-w-xl py-16">
      <PageHeader eyebrow="Privacy & Consent" title="Communication Preferences" subtitle="Manage opt-out preferences for AIVORYX marketing emails and WhatsApp messages." />
      <GlassCard className="p-8">
        {done ? (
          <div className="text-center space-y-3 py-4">
            <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-400" />
            <p className="font-semibold">Unsubscribed Successfully</p>
            <p className="text-xs opacity-75">Future marketing workflows will skip <code>{email}</code>.</p>
          </div>
        ) : (
          <form onSubmit={submit} className="space-y-4">
            <ErrorBanner message={error} />
            <div>
              <label className="mb-1 block text-xs opacity-75">Email Address *</label>
              <input required type="email" className="input-field" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs opacity-75">Reason (optional)</label>
              <input className="input-field" value={reason} onChange={(e) => setReason(e.target.value)} />
            </div>
            <button type="submit" className="btn-primary w-full">Unsubscribe from All Marketing</button>
          </form>
        )}
      </GlassCard>
    </div>
  );
}
