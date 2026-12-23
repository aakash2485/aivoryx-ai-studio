"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { PortfolioItem } from "@/types";
import { EmptyState, GlassCard, LoadingState, PageHeader } from "@/components/ui/Primitives";

export default function PortfolioPage() {
  const [items, setItems] = useState<PortfolioItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<PortfolioItem[]>("/public/portfolio", {}, false)
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="section-container py-16">
      <PageHeader
        eyebrow="Architecture Showcase"
        title="Portfolio & Reference Blueprints"
        subtitle="Real technical architectures implemented in AIVORYX AI STUDIO. Reference blueprints are clearly labeled so you always know what is a template vs. live client work."
      />
      {loading ? (
        <LoadingState />
      ) : items.length === 0 ? (
        <EmptyState title="No portfolio entries yet" description="Connect the backend API to display published blueprints." />
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => (
            <GlassCard key={item.slug} className="flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="font-semibold text-electric">{item.category}</span>
                  {item.is_blueprint && (
                    <span className="rounded-full border border-amber-400/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-medium text-amber-300">
                      Reference Blueprint
                    </span>
                  )}
                </div>
                <h2 className="mt-3 font-display text-xl font-semibold">{item.title}</h2>
                <p className="mt-2 text-sm opacity-75">{item.summary}</p>
                {item.architecture_notes && (
                  <p className="mt-3 text-xs opacity-65 italic">{item.architecture_notes}</p>
                )}
              </div>
              <div className="mt-5 flex flex-wrap gap-1.5 border-t border-slate-500/15 pt-4">
                {item.tech_stack.map((tech) => (
                  <span key={tech} className="rounded-md border border-slate-500/20 px-2 py-0.5 text-[11px] opacity-80">
                    {tech}
                  </span>
                ))}
              </div>
            </GlassCard>
          ))}
        </div>
      )}
    </div>
  );
}
