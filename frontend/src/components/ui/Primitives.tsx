"use client";

import React from "react";
import { AlertTriangle, Inbox, Loader2 } from "lucide-react";

export function GlassCard({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <div className={`glass rounded-2xl p-6 shadow-glass ${className}`}>{children}</div>;
}

export function StatusBadge({ status }: { status: string }) {
  const s = (status || "").toLowerCase();
  const styles =
    ["paid", "verified", "won", "completed", "approved", "success", "active", "confirmed", "final_offer"].includes(s)
      ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
      : ["failed", "overdue", "lost", "cancelled", "rejected", "error"].includes(s)
      ? "bg-rose-500/15 text-rose-400 border-rose-500/30"
      : ["pending", "pending_approval", "pending_payment", "draft_estimate", "unconfigured", "skipped_no_consent", "rescheduled"].includes(s)
      ? "bg-amber-500/15 text-amber-400 border-amber-500/30"
      : "bg-sky-500/15 text-sky-400 border-sky-500/30";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${styles}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-16 text-sm opacity-75">
      <Loader2 className="h-5 w-5 animate-spin text-electric" />
      <span>{label}</span>
    </div>
  );
}

export function EmptyState({ title, description, action }: { title: string; description: string; action?: React.ReactNode }) {
  return (
    <div className="glass flex flex-col items-center justify-center rounded-2xl p-10 text-center">
      <Inbox className="mb-3 h-8 w-8 text-electric opacity-80" />
      <h3 className="text-base font-semibold">{title}</h3>
      <p className="mt-1 max-w-md text-sm opacity-70">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  if (!message) return null;
  return (
    <div className="flex items-start gap-2.5 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3.5 text-sm text-rose-300">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{message}</span>
    </div>
  );
}

export function PageHeader({ eyebrow, title, subtitle }: { eyebrow?: string; title: string; subtitle?: string }) {
  return (
    <div className="mb-10 max-w-3xl">
      {eyebrow && (
        <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-electric">{eyebrow}</p>
      )}
      <h1 className="font-display text-3xl font-bold tracking-tight sm:text-5xl">{title}</h1>
      {subtitle && <p className="mt-4 text-base leading-relaxed opacity-75 sm:text-lg">{subtitle}</p>}
    </div>
  );
}
