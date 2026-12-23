"use client";

import React, { useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ErrorBanner, GlassCard } from "@/components/ui/Primitives";

export default function ProfilePage() {
  const { user, refreshMe } = useAuth();
  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    company: user?.company || "",
    phone: user?.phone || "",
    country: user?.country || "India",
    preferred_language: user?.preferred_language || "en",
    preferred_currency: user?.preferred_currency || "INR",
    timezone: user?.timezone || "Asia/Kolkata",
    tax_id: "",
  });
  const [saved, setSaved] = useState("");
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaved("");
    setError("");
    const payload: Record<string, any> = { ...form };
    if (!payload.tax_id) delete payload.tax_id;
    try {
      await apiFetch("/auth/profile", { method: "PUT", body: JSON.stringify(payload) });
      await refreshMe();
      setSaved("Profile updated securely. Sensitive Tax ID is encrypted with Fernet at rest.");
      setForm((f) => ({ ...f, tax_id: "" }));
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <GlassCard className="max-w-2xl p-8">
      <h1 className="font-display text-2xl font-bold mb-1">Profile & Security Settings</h1>
      <p className="text-xs opacity-70 mb-6">
        Current Tax ID status: <strong>{user?.tax_id_masked || "Not set"}</strong>
      </p>
      <ErrorBanner message={error} />
      {saved && <div className="mb-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">{saved}</div>}
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <input className="input-field" placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        <input className="input-field" placeholder="Company" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} />
        <input className="input-field" placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
        <input className="input-field" placeholder="Country" value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })} />
        <select className="input-field" value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value as any })}>
          <option value="en" className="text-black">English</option>
          <option value="hi" className="text-black">हिंदी</option>
          <option value="gu" className="text-black">ગુજરાતી</option>
        </select>
        <select className="input-field" value={form.preferred_currency} onChange={(e) => setForm({ ...form, preferred_currency: e.target.value as any })}>
          <option value="INR" className="text-black">INR (₹)</option>
          <option value="USD" className="text-black">USD ($)</option>
        </select>
        <input className="input-field" placeholder="Timezone (e.g. Asia/Kolkata)" value={form.timezone} onChange={(e) => setForm({ ...form, timezone: e.target.value })} />
        <input className="input-field" placeholder="GST / PAN / EIN (encrypted)" value={form.tax_id} onChange={(e) => setForm({ ...form, tax_id: e.target.value })} />
        <button type="submit" className="btn-primary sm:col-span-2">Save Changes</button>
      </form>
    </GlassCard>
  );
}
