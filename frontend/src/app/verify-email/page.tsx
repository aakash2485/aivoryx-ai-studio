"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, LoadingState, PageHeader } from "@/components/ui/Primitives";

function VerifyInner() {
  const params = useSearchParams();
  const token = params.get("token") || "";
  const [status, setStatus] = useState("verifying");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setMsg("Missing verification token.");
      return;
    }
    apiFetch("/auth/verify-email", { method: "POST", body: JSON.stringify({ token }) }, false)
      .then((res) => {
        setStatus("ok");
        setMsg(res.message);
      })
      .catch((err) => {
        setStatus("error");
        setMsg(err.message);
      });
  }, [token]);

  return (
    <GlassCard className="p-8 text-center">
      {status === "verifying" && <LoadingState label="Verifying your email..." />}
      {status === "ok" && <div className="space-y-4"><p className="text-emerald-400 font-semibold">{msg}</p><Link href="/login" className="btn-primary">Continue to Sign In</Link></div>}
      {status === "error" && <ErrorBanner message={msg} />}
    </GlassCard>
  );
}

export default function VerifyEmailPage() {
  return (
    <div className="section-container max-w-md py-16">
      <PageHeader eyebrow="Account Verification" title="Verify Email" />
      <Suspense><VerifyInner /></Suspense>
    </div>
  );
}
