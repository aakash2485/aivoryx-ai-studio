"use client";

import { useEffect, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { CaseStudy } from "@/types";
import { EmptyState, GlassCard, LoadingState, PageHeader } from "@/components/ui/Primitives";

export default function CaseStudiesPage() {
  const [items, setItems] = useState<CaseStudy[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<CaseStudy[]>("/public/case-studies", {}, false)
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="section-container py-16">
      <PageHeader
        eyebrow="Solution Methodology"
        title="Case Study Blueprints"
        subtitle="Transparent problem-to-architecture blueprints showing how AIVORYX solves real operational challenges without fabricated revenue claims."
      />
      {loading ? (
        <LoadingState />
      ) : items.length === 0 ? (
        <EmptyState title="No case studies published" description="Start the backend API to load solution blueprints." />
      ) : (
        <div className="space-y-6">
          {items.map((cs) => (
            <GlassCard key={cs.slug} className="p-8">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold uppercase tracking-widest text-electric">{cs.industry}</span>
                {cs.is_blueprint && (
                  <span className="rounded-full border border-amber-400/30 bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-medium text-amber-300">
                    Sample Blueprint (Not Fabricated Client Metrics)
                  </span>
                )}
              </div>
              <h2 className="mt-2 font-display text-2xl font-bold">{cs.title}</h2>
              <div className="mt-5 grid gap-6 md:grid-cols-2">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider opacity-60">Challenge</h3>
                  <p className="mt-2 text-sm leading-relaxed opacity-85">{cs.challenge}</p>
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider opacity-60">Solution Architecture</h3>
                  <p className="mt-2 text-sm leading-relaxed opacity-85">{cs.solution}</p>
                </div>
              </div>
              <div className="mt-6">
                <h3 className="text-xs font-semibold uppercase tracking-wider opacity-60 mb-2">Target Scope Outcomes</h3>
                <ul className="grid gap-2 sm:grid-cols-3 text-sm">
                  {cs.expected_outcomes.map((o) => (
                    <li key={o} className="flex items-start gap-2">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                      <span>{o}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </GlassCard>
          ))}
        </div>
      )}
    </div>
  );
}
