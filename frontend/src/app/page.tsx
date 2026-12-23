"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  ArrowRight, Bot, Calendar, CheckCircle2, Code2, Cpu, Globe,
  Megaphone, MessageCircle, Search, ShieldCheck, Smartphone, Sparkles, Video, Workflow,
  PhoneCall, UsersRound, BookOpenCheck, ShoppingBag, PanelsTopLeft, MailCheck,
  ChartNoAxesCombined, Share2, CloudCog, PlugZap,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { ServiceItem } from "@/types";
import { GlassCard } from "@/components/ui/Primitives";

const HeroScene = dynamic(() => import("@/components/three/HeroScene"), { ssr: false });

const ICON_MAP: Record<string, any> = {
  cpu: Cpu, workflow: Workflow, bot: Bot, globe: Globe, smartphone: Smartphone,
  "message-circle": MessageCircle, megaphone: Megaphone, search: Search, video: Video, "code-2": Code2,
  "phone-call": PhoneCall, "users-round": UsersRound, "book-open-check": BookOpenCheck,
  "shopping-bag": ShoppingBag, "panels-top-left": PanelsTopLeft, "mail-check": MailCheck,
  "chart-no-axes-combined": ChartNoAxesCombined, "share-2": Share2, "cloud-cog": CloudCog, "plug-zap": PlugZap,
};

export default function HomePage() {
  const { t } = useI18n();
  const [services, setServices] = useState<ServiceItem[]>([]);
  const [activeTab, setActiveTab] = useState<"lead" | "ai" | "invoicing">("lead");

  useEffect(() => {
    apiFetch<ServiceItem[]>("/public/services", {}, false)
      .then(setServices)
      .catch(() => setServices([]));
  }, []);

  const demoFlows = {
    lead: {
      title: "Automated Lead-to-CRM Flow",
      steps: [
        "1. Visitor submits Contact / Free Demo form with opt-in consent.",
        "2. FastAPI runs duplicate email detection & deterministic lead scoring (0–100).",
        "3. Lead enters the 8-stage Kanban CRM pipeline and logs audit trail.",
        "4. HMAC-signed webhook dispatches n8n workflow for instant notification.",
      ],
    },
    ai: {
      title: "Approval-Gated Gemini AI Quote Flow",
      steps: [
        "1. Client describes project scope in English, Hindi, or Gujarati.",
        "2. Backend calls Google Gemini API securely (key never exposed to browser).",
        "3. Draft estimate is persisted as `draft_estimate` (`is_ai_estimated = true`).",
        "4. Super Admin reviews & approves before it becomes a binding `final_offer`.",
      ],
    },
    invoicing: {
      title: "Manual Dual-Currency Invoicing Flow",
      steps: [
        "1. Super Admin creates an INR or USD invoice with optional discount code.",
        "2. Client reviews invoice details and contacts the team for offline billing instructions.",
        "3. Team records a bank transfer, UPI, cash, or cheque payment manually.",
        "4. Super Admin marks the invoice paid and the action is written to the audit log.",
      ],
    },
  };

  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden py-16 lg:py-24">
        <div className="section-container grid items-center gap-10 lg:grid-cols-12">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="lg:col-span-7 space-y-6"
          >
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-electric">
              {t("hero_eyebrow")}
            </p>
            <h1 className="font-display text-4xl font-bold leading-[1.08] tracking-tight sm:text-6xl">
              {t("hero_title")}
            </h1>
            <p className="max-w-2xl text-base leading-relaxed opacity-75 sm:text-lg">
              {t("hero_subtitle")}
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link href="/demo" className="btn-primary !px-6 !py-3">
                <Sparkles className="h-4 w-4" />
                {t("cta_demo")}
              </Link>
              <Link href="/book" className="btn-secondary !px-6 !py-3">
                <Calendar className="h-4 w-4" />
                {t("cta_book")}
              </Link>
              <Link href="/services" className="btn-secondary !px-6 !py-3">
                {t("cta_services")}
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            {/* Truthful platform capability strip (zero fabricated stats) */}
            <div className="grid grid-cols-2 gap-3 pt-6 sm:grid-cols-4">
              {[
                { val: "20", lbl: "Core AI & Dev Services" },
                { val: "12", lbl: "n8n Workflow Templates" },
                { val: "3", lbl: "Languages (EN · HI · GU)" },
                { val: "INR / USD", lbl: "Manual Invoicing" },
              ].map((s) => (
                <div key={s.lbl} className="glass rounded-xl p-3.5">
                  <div className="font-display text-xl font-bold text-electric">{s.val}</div>
                  <div className="mt-0.5 text-xs opacity-70">{s.lbl}</div>
                </div>
              ))}
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.94 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.8 }}
            className="lg:col-span-5 h-[380px] sm:h-[440px]"
          >
            <HeroScene />
          </motion.div>
        </div>
      </section>

      {/* Interactive Workflow Demonstration */}
      <section className="section-container py-14">
        <GlassCard className="p-6 sm:p-10">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-500/15 pb-5">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-electric">Interactive Architecture</p>
              <h2 className="mt-1 font-display text-2xl font-bold">How AIVORYX Automates Real Operations</h2>
            </div>
            <div className="flex flex-wrap gap-2">
              {(["lead", "ai", "invoicing"] as const).map((k) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setActiveTab(k)}
                  className={`rounded-lg px-3.5 py-2 text-xs font-semibold uppercase tracking-wide transition ${
                    activeTab === k
                      ? "bg-gradient-to-r from-cyan-500 to-violet-600 text-white"
                      : "border border-slate-500/20 opacity-75 hover:opacity-100"
                  }`}
                >
                  {k === "lead" ? "CRM & n8n" : k === "ai" ? "AI Quotes" : "Invoicing"}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-6 grid gap-6 md:grid-cols-2">
            <div>
              <h3 className="text-lg font-semibold">{demoFlows[activeTab].title}</h3>
              <ul className="mt-4 space-y-3 text-sm opacity-85">
                {demoFlows[activeTab].steps.map((step) => (
                  <li key={step} className="flex items-start gap-2.5">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-electric" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl border border-slate-500/20 bg-slate-950/60 p-5 text-slate-100 flex flex-col justify-between">
              <div className="space-y-2 text-xs font-mono opacity-85">
                <div className="text-cyan-400">POST /api/v1/{activeTab === "lead" ? "public/contact" : activeTab === "ai" ? "ai/quote-generator" : "payments/invoices/{id}/mark-paid"}</div>
                <div>Security: JWT RBAC · Rate Limit · HMAC Verification</div>
                <div>Database: PostgreSQL + Alembic Migrations</div>
                <div>Audit: Immutable AuditLog recorded per mutation</div>
              </div>
              <div className="mt-5 flex items-center gap-2 text-xs text-emerald-400">
                <ShieldCheck className="h-4 w-4" />
                Zero fabricated metrics. Honest integration status reporting.
              </div>
            </div>
          </div>
        </GlassCard>
      </section>

      {/* Services Showcase */}
      <section className="section-container py-14">
        <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-electric">Services</p>
            <h2 className="mt-1 font-display text-3xl font-bold">{t("services_heading")}</h2>
            <p className="mt-2 text-sm opacity-75">{t("services_sub")}</p>
          </div>
          <Link href="/services" className="btn-secondary">
            View All Services <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {services.slice(0, 9).map((svc, idx) => {
            const Icon = ICON_MAP[svc.icon] || Sparkles;
            return (
              <motion.div
                key={svc.slug}
                initial={{ opacity: 0, y: 12 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: Math.min(idx * 0.04, 0.25) }}
              >
                <Link href={`/services/${svc.slug}`} className="block h-full">
                  <GlassCard className="flex h-full flex-col justify-between transition hover:border-cyan-400/50">
                    <div>
                      <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500/20 to-violet-600/25 text-electric">
                        <Icon className="h-5 w-5" />
                      </div>
                      <h3 className="font-display text-lg font-semibold">{svc.name}</h3>
                      <p className="mt-2 text-sm leading-relaxed opacity-75">{svc.short_description}</p>
                    </div>
                    <div className="mt-5 flex items-center justify-between border-t border-slate-500/15 pt-3 text-xs">
                      <span className="font-semibold text-electric">
                        Custom Quote
                      </span>
                      <span className="opacity-65">{svc.delivery_timeline}</span>
                    </div>
                  </GlassCard>
                </Link>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* CTA Banner */}
      <section className="section-container py-10">
        <GlassCard className="flex flex-col items-start justify-between gap-6 p-8 md:flex-row md:items-center md:p-12">
          <div className="max-w-xl">
            <h2 className="font-display text-2xl font-bold sm:text-3xl">
              Ready to Automate Smarter & Market Better?
            </h2>
            <p className="mt-2 text-sm opacity-75">
              Test our live ROI Calculator, explore the AI Studio, or book a 15/30/60-minute strategy call in your local timezone.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link href="/ai-studio" className="btn-primary !px-6 !py-3">Open AI Studio</Link>
            <Link href="/book" className="btn-secondary !px-6 !py-3">Book a Meeting</Link>
          </div>
        </GlassCard>
      </section>
    </div>
  );
}
