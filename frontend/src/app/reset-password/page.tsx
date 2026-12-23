"use client";

import React, { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, PageHeader } from "@/components/ui/Primitives";

function ResetForm() {
  const params = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [password, setPassword] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await apiFetch("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: password }),
      }, false);
      setMsg(res.message);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <GlassCard className="p-8 space-y-4">
      <ErrorBanner message={error} />
      {msg ? (
        <div className="space-y-3 text-sm">
          <p className="text-emerald-300">{msg}</p>
          <Link href="/login" className="btn-primary w-full">Sign In</Link>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <input required placeholder="Reset Token" className="input-field" value={token} onChange={(e) => setToken(e.target.value)} />
          <input required minLength={8} type="password" placeholder="New Password (min 8 chars)" className="input-field" value={password} onChange={(e) => setPassword(e.target.value)} />
          <button type="submit" className="btn-primary w-full">Reset Password</button>
        </form>
      )}
    </GlassCard>
  );
}

export default function ResetPasswordPage() {
  return (
    <div className="section-container max-w-md py-16">
      <PageHeader eyebrow="Security" title="Reset Password" />
      <Suspense><ResetForm /></Suspense>
    </div>
  );
}
