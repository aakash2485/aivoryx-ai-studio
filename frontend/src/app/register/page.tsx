"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useState } from "react";
import { useAuth } from "@/lib/auth";
import { ErrorBanner, GlassCard, PageHeader } from "@/components/ui/Primitives";

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [form, setForm] = useState({
    full_name: "", email: "", password: "", company: "", phone: "",
    country: "India", preferred_language: "en", preferred_currency: "INR",
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await register(form);
      router.push("/dashboard/client");
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="section-container max-w-lg py-16">
      <PageHeader eyebrow="Client Onboarding" title="Create Account" subtitle="Request quotes, track projects, upload documents, manage invoices, and book meetings." />
      <GlassCard className="p-8 space-y-4">
        <ErrorBanner message={error} />
        <form onSubmit={onSubmit} className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs opacity-75">Full Name *</label>
            <input required className="input-field" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs opacity-75">Email *</label>
            <input required type="email" className="input-field" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs opacity-75">Password (min 8 characters) *</label>
            <input required minLength={8} type="password" className="input-field" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs opacity-75">Company</label>
            <input className="input-field" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs opacity-75">Phone</label>
            <input className="input-field" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs opacity-75">Language</label>
            <select className="input-field" value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}>
              <option value="en" className="text-black">English</option>
              <option value="hi" className="text-black">हिंदी</option>
              <option value="gu" className="text-black">ગુજરાતી</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs opacity-75">Currency</label>
            <select className="input-field" value={form.preferred_currency} onChange={(e) => setForm({ ...form, preferred_currency: e.target.value })}>
              <option value="INR" className="text-black">INR (₹)</option>
              <option value="USD" className="text-black">USD ($)</option>
            </select>
          </div>
          <button type="submit" disabled={loading} className="btn-primary sm:col-span-2 w-full mt-2">
            {loading ? "Creating Account..." : "Create Client Account"}
          </button>
        </form>
        <p className="text-center text-xs opacity-75">
          Already registered? <Link href="/login" className="text-electric hover:underline">Sign in</Link>
        </p>
      </GlassCard>
    </div>
  );
}
