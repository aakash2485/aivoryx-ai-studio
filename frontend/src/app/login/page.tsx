"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ErrorBanner, GlassCard, PageHeader } from "@/components/ui/Primitives";

export default function LoginPage() {
  const router = useRouter();
  const { login, dashboardPath } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const user = await login(email, password);
      router.push(dashboardPath(user));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleLogin = async () => {
    setError("");
    try {
      const res = await apiFetch<{ authorization_url: string }>("/auth/google/login", {}, false);
      window.location.href = res.authorization_url;
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="section-container max-w-md py-16">
      <PageHeader eyebrow="Portal Access" title="Sign In" subtitle="Access your Super Admin, Client, or Employee dashboard." />
      <GlassCard className="p-8 space-y-4">
        <ErrorBanner message={error} />
        <form onSubmit={onSubmit} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs opacity-75">Email</label>
            <input required type="email" className="input-field" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div>
            <div className="mb-1 flex justify-between text-xs">
              <label className="opacity-75">Password</label>
              <Link href="/forgot-password" className="text-electric hover:underline">Forgot password?</Link>
            </div>
            <input required type="password" className="input-field" value={password} onChange={(e) => setPassword(e.target.value)} />
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full">
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>
        <div className="relative py-2 text-center text-xs opacity-50">OR</div>
        <button type="button" onClick={handleGoogleLogin} className="btn-secondary w-full">
          Continue with Google OAuth
        </button>
        <p className="text-center text-xs opacity-75 pt-2">
          New client? <Link href="/register" className="text-electric hover:underline">Create an account</Link>
        </p>
      </GlassCard>
    </div>
  );
}
