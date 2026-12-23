"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, Moon, Sparkles, Sun, X } from "lucide-react";
import { useTheme } from "@/lib/theme";
import { useI18n } from "@/lib/i18n";
import { useCurrency } from "@/lib/currency";
import { useAuth } from "@/lib/auth";
import type { Language } from "@/types";

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  const { theme, toggleTheme } = useTheme();
  const { lang, setLang, t } = useI18n();
  const { currency, setCurrency } = useCurrency();
  const { user, dashboardPath } = useAuth();

  const links = [
    { href: "/", label: t("nav_home") },
    { href: "/services", label: t("nav_services") },
    { href: "/ai-studio", label: t("nav_ai_studio") },
    { href: "/portfolio", label: t("nav_portfolio") },
    { href: "/blog", label: t("nav_blog") },
    { href: "/book", label: t("nav_book") },
    { href: "/contact", label: t("nav_contact") },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-slate-500/15 backdrop-blur-xl bg-white/75 dark:bg-[#05070d]/80">
      <div className="section-container flex h-16 items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5 shrink-0">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-violet-600 shadow-electric">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div className="leading-none">
            <div className="font-display text-sm font-bold tracking-wider">AIVORYX</div>
            <div className="text-[10px] font-medium tracking-[0.18em] text-electric">AI STUDIO</div>
          </div>
        </Link>

        <nav className="hidden lg:flex items-center gap-1" aria-label="Primary Navigation">
          {links.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                  active ? "text-electric bg-cyan-500/10" : "opacity-80 hover:opacity-100 hover:text-electric"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden md:flex items-center gap-2 shrink-0">
          <select
            aria-label="Language"
            value={lang}
            onChange={(e) => setLang(e.target.value as Language)}
            className="rounded-lg border border-slate-500/20 bg-transparent px-2 py-1 text-xs font-medium outline-none"
          >
            <option value="en" className="text-black">EN</option>
            <option value="hi" className="text-black">हिंदी</option>
            <option value="gu" className="text-black">ગુજ</option>
          </select>

          <button
            type="button"
            onClick={() => setCurrency(currency === "INR" ? "USD" : "INR")}
            className="rounded-lg border border-slate-500/20 px-2.5 py-1 text-xs font-semibold hover:border-cyan-400"
            title="Switch currency"
          >
            {currency === "INR" ? "₹ INR" : "$ USD"}
          </button>

          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="rounded-lg border border-slate-500/20 p-1.5 hover:border-cyan-400"
          >
            {theme === "dark" ? <Sun className="h-4 w-4 text-amber-300" /> : <Moon className="h-4 w-4 text-slate-700" />}
          </button>

          <Link href={user ? dashboardPath() : "/login"} className="btn-primary !py-1.5 !px-4 !text-xs">
            {user ? t("nav_dashboard") : t("nav_login")}
          </Link>
        </div>

        <button
          type="button"
          className="lg:hidden rounded-lg border border-slate-500/20 p-2"
          aria-label="Toggle navigation menu"
          onClick={() => setOpen((v) => !v)}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="lg:hidden border-t border-slate-500/15 px-4 pb-5 pt-3 space-y-2 bg-white/95 dark:bg-[#05070d]/95">
          {links.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setOpen(false)}
              className="block rounded-lg px-3 py-2 text-sm font-medium hover:bg-cyan-500/10"
            >
              {item.label}
            </Link>
          ))}
          <div className="flex flex-wrap items-center gap-2 pt-3 border-t border-slate-500/15">
            <select
              aria-label="Mobile language"
              value={lang}
              onChange={(e) => setLang(e.target.value as Language)}
              className="rounded-lg border border-slate-500/25 bg-transparent px-2.5 py-1.5 text-xs"
            >
              <option value="en" className="text-black">English</option>
              <option value="hi" className="text-black">हिंदी</option>
              <option value="gu" className="text-black">ગુજરાતી</option>
            </select>
            <button
              type="button"
              onClick={() => setCurrency(currency === "INR" ? "USD" : "INR")}
              className="rounded-lg border border-slate-500/25 px-3 py-1.5 text-xs font-semibold"
            >
              {currency === "INR" ? "₹ INR" : "$ USD"}
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-lg border border-slate-500/25 px-3 py-1.5 text-xs"
            >
              {theme === "dark" ? "Light Mode" : "Dark Mode"}
            </button>
            <Link
              href={user ? dashboardPath() : "/login"}
              onClick={() => setOpen(false)}
              className="btn-primary w-full mt-2"
            >
              {user ? t("nav_dashboard") : t("nav_login")}
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
