"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, Check } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ServiceItem } from "@/types";
import { EmptyState, GlassCard, LoadingState, PageHeader } from "@/components/ui/Primitives";

export default function ServicesPage() {
  const [services, setServices] = useState<ServiceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [category, setCategory] = useState("All");

  useEffect(() => {
    apiFetch<ServiceItem[]>("/public/services", {}, false)
      .then(setServices)
      .catch(() => setServices([]))
      .finally(() => setLoading(false));
  }, []);

  const categories = ["All", ...Array.from(new Set(services.map((s) => s.category)))];
  const filtered = category === "All" ? services : services.filter((s) => s.category === category);

  return (
    <div className="section-container py-16">
      <PageHeader
        eyebrow={`${services.length} Specialized Capabilities`}
        title="Services Built for Revenue & Automation"
        subtitle="Filter by category to explore deliverables, timelines, and custom project scopes."
      />

      <div className="mb-8 flex flex-wrap gap-2">
        {categories.map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => setCategory(cat)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
              category === cat
                ? "bg-gradient-to-r from-cyan-500 to-violet-600 text-white"
                : "glass opacity-80 hover:opacity-100"
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {loading ? (
        <LoadingState label="Loading services..." />
      ) : filtered.length === 0 ? (
        <EmptyState title="No services found" description="Start the FastAPI backend to load the 10 seeded services." />
      ) : (
        <div className="grid gap-6 md:grid-cols-2">
          {filtered.map((svc) => (
            <GlassCard key={svc.slug} className="flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wider text-electric">{svc.category}</span>
                  <span className="text-xs opacity-65">{svc.delivery_timeline}</span>
                </div>
                <h2 className="mt-2 font-display text-xl font-bold">{svc.name}</h2>
                <p className="mt-2 text-sm opacity-75">{svc.short_description}</p>
                <ul className="mt-4 space-y-1.5 text-xs opacity-85">
                  {svc.features.map((f) => (
                    <li key={f} className="flex items-center gap-2">
                      <Check className="h-3.5 w-3.5 text-electric shrink-0" /> {f}
                    </li>
                  ))}
                </ul>
              </div>
              <div className="mt-6 flex items-center justify-between border-t border-slate-500/15 pt-4">
                <div className="text-sm font-bold text-electric">
                  Custom Quote
                </div>
                <div className="flex gap-2">
                  <Link href={`/services/${svc.slug}`} className="btn-secondary !py-1.5 !px-3 !text-xs">
                    Details <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                  <Link href={`/book?topic=${encodeURIComponent(svc.name)}`} className="btn-primary !py-1.5 !px-3 !text-xs">
                    Book Call
                  </Link>
                </div>
              </div>
            </GlassCard>
          ))}
        </div>
      )}
    </div>
  );
}
