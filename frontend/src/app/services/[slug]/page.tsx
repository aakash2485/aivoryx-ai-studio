"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ServiceItem } from "@/types";
import { ErrorBanner, GlassCard, LoadingState } from "@/components/ui/Primitives";

export default function ServiceDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const [svc, setSvc] = useState<ServiceItem | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!slug) return;
    apiFetch<ServiceItem>(`/public/services/${slug}`, {}, false)
      .then(setSvc)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [slug]);

  if (loading) return <div className="section-container py-16"><LoadingState /></div>;
  if (error || !svc) return <div className="section-container py-16"><ErrorBanner message={error || "Service not found"} /></div>;

  return (
    <div className="section-container py-16">
      <Link href="/services" className="mb-6 inline-flex items-center gap-2 text-sm opacity-75 hover:text-electric">
        <ArrowLeft className="h-4 w-4" /> Back to Services
      </Link>
      <div className="grid gap-8 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-6">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-electric">{svc.category}</p>
          <h1 className="font-display text-3xl font-bold sm:text-5xl">{svc.name}</h1>
          <p className="text-base leading-relaxed opacity-80">{svc.full_description}</p>
          <GlassCard>
            <h2 className="font-display text-lg font-semibold mb-4">Core Capabilities</h2>
            <ul className="grid gap-3 sm:grid-cols-2 text-sm">
              {svc.features.map((f) => (
                <li key={f} className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-electric" />
                  <span>{f}</span>
                </li>
              ))}
            </ul>
          </GlassCard>
          <GlassCard>
            <h2 className="font-display text-lg font-semibold mb-4">Deliverables</h2>
            <ul className="grid gap-3 sm:grid-cols-2 text-sm">
              {svc.deliverables.map((d) => (
                <li key={d} className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                  <span>{d}</span>
                </li>
              ))}
            </ul>
          </GlassCard>
        </div>

        <GlassCard className="h-fit space-y-5">
          <div>
            <div className="text-xs opacity-65">Custom Scope &amp; Estimate</div>
            <div className="mt-1 font-display text-2xl font-bold text-electric">Custom Quote</div>
            <div className="mt-1 text-xs opacity-65">Typical timeline: {svc.delivery_timeline}</div>
          </div>
          <Link href={`/book?topic=${encodeURIComponent(svc.name)}`} className="btn-primary w-full">
            Book Discovery Call
          </Link>
          <Link href="/ai-studio?tool=quote" className="btn-secondary w-full">
            Generate AI Draft Quote
          </Link>
          <Link href="/contact" className="btn-secondary w-full">
            Send Detailed Inquiry
          </Link>
        </GlassCard>
      </div>
    </div>
  );
}
