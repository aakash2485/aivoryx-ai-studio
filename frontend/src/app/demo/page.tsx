"use client";

import Link from "next/link";
import { useState } from "react";
import { apiFetch } from "@/lib/api";
import { useCurrency } from "@/lib/currency";
import { GlassCard, PageHeader } from "@/components/ui/Primitives";

export default function FreeDemoPage() {
  const { currency, formatAmount } = useCurrency();
  const [inputs, setInputs] = useState({
    monthly_leads: 200,
    avg_deal_value: currency === "USD" ? 1200 : 45000,
    current_conversion_rate: 3,
    hours_saved_per_week: 12,
    hourly_cost: currency === "USD" ? 45 : 800,
    projected_lift_percent: 25,
    monthly_service_cost: currency === "USD" ? 699 : 59999,
  });
  const [roi, setRoi] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const calc = async () => {
    setLoading(true);
    try {
      const res = await apiFetch("/ai/roi-calculator", {
        method: "POST",
        body: JSON.stringify({ ...inputs, currency }),
      });
      setRoi(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="section-container py-16">
      <PageHeader
        eyebrow="Interactive Sandbox"
        title="Free AI & Automation Demo"
        subtitle="Test our transparent deterministic ROI Calculator instantly, or jump into the full Gemini AI Studio for audits, quotes, and multilingual chat."
      />
      <div className="grid gap-8 lg:grid-cols-2">
        <GlassCard className="p-8 space-y-4">
          <h2 className="font-display text-xl font-bold">Live Automation ROI Calculator ({currency})</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            {[
              { key: "monthly_leads", label: "Monthly Leads" },
              { key: "avg_deal_value", label: `Avg Deal Value (${currency})` },
              { key: "current_conversion_rate", label: "Current Conversion (%)" },
              { key: "projected_lift_percent", label: "Expected Lift (%)" },
              { key: "hours_saved_per_week", label: "Manual Hours Saved / Week" },
              { key: "hourly_cost", label: `Team Hourly Cost (${currency})` },
              { key: "monthly_service_cost", label: `Monthly Automation Cost (${currency})` },
            ].map((f) => (
              <div key={f.key}>
                <label className="mb-1 block text-xs opacity-75">{f.label}</label>
                <input
                  type="number"
                  className="input-field"
                  value={(inputs as any)[f.key]}
                  onChange={(e) => setInputs({ ...inputs, [f.key]: Number(e.target.value) })}
                />
              </div>
            ))}
          </div>
          <button type="button" onClick={calc} disabled={loading} className="btn-primary w-full">
            {loading ? "Calculating..." : "Calculate Projected ROI"}
          </button>
        </GlassCard>

        <GlassCard className="p-8 flex flex-col justify-between">
          {roi ? (
            <div className="space-y-4">
              <h2 className="font-display text-xl font-bold text-electric">Calculated Projection</h2>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-xl border border-slate-500/20 p-3">
                  <div className="text-xs opacity-65">Incremental Monthly Revenue</div>
                  <div className="font-display text-xl font-bold">{formatAmount(roi.incremental_monthly_revenue, roi.currency)}</div>
                </div>
                <div className="rounded-xl border border-slate-500/20 p-3">
                  <div className="text-xs opacity-65">Monthly Time Savings</div>
                  <div className="font-display text-xl font-bold">{formatAmount(roi.monthly_time_savings_value, roi.currency)}</div>
                </div>
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3">
                  <div className="text-xs opacity-75">Net Monthly Gain</div>
                  <div className="font-display text-xl font-bold text-emerald-400">{formatAmount(roi.net_monthly_gain, roi.currency)}</div>
                </div>
                <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3">
                  <div className="text-xs opacity-75">Estimated ROI</div>
                  <div className="font-display text-xl font-bold text-electric">{roi.roi_percent !== null ? `${roi.roi_percent}%` : "N/A"}</div>
                </div>
              </div>
              <p className="text-xs opacity-65 italic">{roi.disclaimer}</p>
            </div>
          ) : (
            <div className="py-12 text-center opacity-75 text-sm">
              Enter your real assumptions on the left and click Calculate to run the backend deterministic ROI formula.
            </div>
          )}
          <div className="mt-6 flex flex-wrap gap-3 border-t border-slate-500/15 pt-5">
            <Link href="/ai-studio" className="btn-primary">Open Full AI Studio</Link>
            <Link href="/book" className="btn-secondary">Book Live Demo Call</Link>
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
