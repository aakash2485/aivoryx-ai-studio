"use client";

import Link from "next/link";
import { Sparkles } from "lucide-react";
import { useI18n } from "@/lib/i18n";

export default function Footer() {
  const { t } = useI18n();
  return (
    <footer className="mt-20 border-t border-slate-500/15 bg-white/50 dark:bg-[#04060b]/90">
      <div className="section-container py-14 grid gap-10 md:grid-cols-4">
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-violet-600">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <span className="font-display text-sm font-bold tracking-wider">AIVORYX AI STUDIO</span>
          </div>
          <p className="text-sm opacity-70">{t("tagline")}</p>
          <p className="text-xs opacity-60">{t("footer_note")}</p>
        </div>

        <div>
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-widest text-electric">Platform</h3>
          <ul className="space-y-2 text-sm opacity-75">
            <li><Link href="/services" className="hover:text-electric">Services</Link></li>
            <li><Link href="/ai-studio" className="hover:text-electric">AI Studio Suite</Link></li>
            <li><Link href="/demo" className="hover:text-electric">Free Interactive Demo</Link></li>
            <li><Link href="/book" className="hover:text-electric">Book a Meeting</Link></li>
          </ul>
        </div>

        <div>
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-widest text-electric">Resources</h3>
          <ul className="space-y-2 text-sm opacity-75">
            <li><Link href="/about" className="hover:text-electric">About Us</Link></li>
            <li><Link href="/portfolio" className="hover:text-electric">Portfolio Blueprints</Link></li>
            <li><Link href="/case-studies" className="hover:text-electric">Case Study Blueprints</Link></li>
            <li><Link href="/blog" className="hover:text-electric">Engineering Blog</Link></li>
            <li><Link href="/faq" className="hover:text-electric">FAQ</Link></li>
          </ul>
        </div>

        <div>
          <h3 className="mb-3 text-xs font-semibold uppercase tracking-widest text-electric">Portals & Trust</h3>
          <ul className="space-y-2 text-sm opacity-75">
            <li><Link href="/login" className="hover:text-electric">Client / Staff Sign In</Link></li>
            <li><Link href="/register" className="hover:text-electric">Create Client Account</Link></li>
            <li><Link href="/contact" className="hover:text-electric">Contact Studio</Link></li>
            <li><Link href="/unsubscribe" className="hover:text-electric">Consent & Unsubscribe</Link></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-slate-500/15 py-5 text-center text-xs opacity-60">
        © {new Date().getFullYear()} AIVORYX AI STUDIO. Built with Next.js, FastAPI, PostgreSQL, Google Gemini & n8n.
      </div>
    </footer>
  );
}
