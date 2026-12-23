"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Mail, Globe, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, PageHeader } from "@/components/ui/Primitives";
import type { ServiceItem } from "@/types";

export default function ContactPage() {
  const [services, setServices] = useState<ServiceItem[]>([]);
  const [form, setForm] = useState({
    name: "", email: "", phone: "", company: "", website: "",
    country: "India", service_interest: "AI Automation Systems",
    budget_range: "₹50,000 – ₹2,50,000", message: "", referral_code: "",
    marketing_consent: false, whatsapp_opt_in: false,
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<{ id: number; lead_score: number; duplicate_detected: boolean } | null>(null);

  useEffect(() => {
    apiFetch<ServiceItem[]>("/public/services", {}, false).then(setServices).catch(() => setServices([]));
  }, []);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const res = await apiFetch("/public/contact", {
        method: "POST",
        body: JSON.stringify({ ...form, source: "website" }),
      }, false);
      setResult(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="section-container py-16">
      <PageHeader
        eyebrow="Start a Project"
        title="Contact AIVORYX AI STUDIO"
        subtitle="Submit your inquiry directly into our CRM. We score, route, and respect your explicit communication consent preferences."
      />
      <div className="grid gap-8 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <GlassCard className="p-8">
            {result ? (
              <div className="space-y-4 py-6 text-center">
                <CheckCircle2 className="mx-auto h-12 w-12 text-emerald-400" />
                <h2 className="font-display text-2xl font-bold">Inquiry Saved to CRM</h2>
                <p className="text-sm opacity-80">
                  Reference ID #{result.id} · Qualification Score: <span className="font-bold text-electric">{result.lead_score}/100</span>
                  {result.duplicate_detected && " (Duplicate email flagged for team merge)"}
                </p>
                <button type="button" onClick={() => setResult(null)} className="btn-secondary mt-3">
                  Send Another Inquiry
                </button>
              </div>
            ) : (
              <form onSubmit={onSubmit} className="space-y-4">
                <ErrorBanner message={error} />
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-medium opacity-75">Full Name *</label>
                    <input required className="input-field" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium opacity-75">Work Email *</label>
                    <input required type="email" className="input-field" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium opacity-75">Phone / WhatsApp</label>
                    <input className="input-field" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium opacity-75">Company</label>
                    <input className="input-field" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium opacity-75">Service Interest</label>
                    <select className="input-field" value={form.service_interest} onChange={(e) => setForm({ ...form, service_interest: e.target.value })}>
                      {services.map((service) => (
                        <option key={service.slug} value={service.name} className="text-black">{service.name}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium opacity-75">Budget Range</label>
                    <input className="input-field" value={form.budget_range} onChange={(e) => setForm({ ...form, budget_range: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium opacity-75">Website URL</label>
                    <input className="input-field" placeholder="https://" value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-medium opacity-75">Referral Code (optional)</label>
                    <input className="input-field" value={form.referral_code} onChange={(e) => setForm({ ...form, referral_code: e.target.value })} />
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium opacity-75">Project Details</label>
                  <textarea rows={4} className="input-field" value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} />
                </div>
                <div className="space-y-2 text-xs opacity-85">
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={form.marketing_consent} onChange={(e) => setForm({ ...form, marketing_consent: e.target.checked })} />
                    I consent to receive follow-up emails and product updates (unsubscribe anytime).
                  </label>
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={form.whatsapp_opt_in} onChange={(e) => setForm({ ...form, whatsapp_opt_in: e.target.checked })} />
                    I opt in to WhatsApp support notifications for this inquiry.
                  </label>
                </div>
                <button type="submit" disabled={submitting} className="btn-primary w-full sm:w-auto !px-8 !py-3">
                  {submitting ? "Submitting..." : "Submit Inquiry"}
                </button>
              </form>
            )}
          </GlassCard>
        </div>

        <div className="space-y-4">
          <GlassCard>
            <Mail className="mb-2 h-5 w-5 text-electric" />
            <h2 className="font-semibold">Global Sales & Support</h2>
            <p className="mt-1 text-sm opacity-75">Configure official SMTP & WhatsApp contact details via <code>.env</code>.</p>
          </GlassCard>
          <GlassCard>
            <Globe className="mb-2 h-5 w-5 text-electric" />
            <h2 className="font-semibold">Languages & Timezones</h2>
            <p className="mt-1 text-sm opacity-75">English, Hindi & Gujarati across IST, UTC, EST, PST, GMT, GST & SGT.</p>
          </GlassCard>
          <GlassCard>
            <ShieldCheck className="mb-2 h-5 w-5 text-emerald-400" />
            <h2 className="font-semibold">Zero Spam Guarantee</h2>
            <p className="mt-1 text-sm opacity-75">All marketing workflows verify your explicit consent ledger before dispatching.</p>
          </GlassCard>
        </div>
      </div>
    </div>
  );
}
