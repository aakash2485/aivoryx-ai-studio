"use client";

import React, { useState } from "react";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, PageHeader } from "@/components/ui/Primitives";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await apiFetch("/auth/forgot-password", { method: "POST", body: JSON.stringify({ email }) }, false);
      setMsg(`${res.message}${res.smtp_configured ? "" : " (Note: SMTP is not configured in .env yet.)"}`);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="section-container max-w-md py-16">
      <PageHeader eyebrow="Account Recovery" title="Forgot Password" />
      <GlassCard className="p-8 space-y-4">
        <ErrorBanner message={error} />
        {msg ? (
          <p className="text-sm text-emerald-300">{msg}</p>
        ) : (
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="mb-1 block text-xs opacity-75">Registered Email</label>
              <input required type="email" className="input-field" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <button type="submit" className="btn-primary w-full">Request Reset Link</button>
          </form>
        )}
      </GlassCard>
    </div>
  );
}
