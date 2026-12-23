"use client";

import { useEffect, useState } from "react";
import { ChevronDown } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { FAQItem } from "@/types";
import { GlassCard, LoadingState, PageHeader } from "@/components/ui/Primitives";

export default function FAQPage() {
  const [faqs, setFaqs] = useState<FAQItem[]>([]);
  const [openId, setOpenId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<FAQItem[]>("/public/faqs", {}, false)
      .then((data) => {
        setFaqs(data);
        if (data[0]) setOpenId(data[0].id);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="section-container max-w-4xl py-16">
      <PageHeader
        eyebrow="Frequently Asked Questions"
        title="Clear Answers on Security, AI, Billing & Support"
        subtitle="Everything you need to know about working with AIVORYX AI STUDIO."
      />
      {loading ? (
        <LoadingState />
      ) : (
        <div className="space-y-3">
          {faqs.map((faq) => {
            const open = openId === faq.id;
            return (
              <GlassCard key={faq.id} className="p-0 overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenId(open ? null : faq.id)}
                  className="flex w-full items-center justify-between gap-4 p-5 text-left"
                >
                  <div>
                    <span className="text-[10px] font-semibold uppercase tracking-widest text-electric">{faq.category}</span>
                    <div className="mt-1 font-semibold">{faq.question}</div>
                  </div>
                  <ChevronDown className={`h-5 w-5 shrink-0 transition-transform ${open ? "rotate-180 text-electric" : ""}`} />
                </button>
                {open && <div className="border-t border-slate-500/15 px-5 py-4 text-sm opacity-80">{faq.answer}</div>}
              </GlassCard>
            );
          })}
        </div>
      )}
    </div>
  );
}
