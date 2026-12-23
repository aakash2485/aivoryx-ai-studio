"use client";

import React, { useEffect, useState } from "react";
import { Bot, Calculator, FileText, Globe, Megaphone, Sparkles, Target, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { useCurrency } from "@/lib/currency";
import { ErrorBanner, GlassCard, PageHeader, StatusBadge } from "@/components/ui/Primitives";

type ToolId = "chatbot" | "consultant" | "quote" | "audit" | "content" | "marketing" | "lead_score" | "roi";

const TOOLS: { id: ToolId; label: string; icon: any }[] = [
  { id: "chatbot", label: "24/7 AI Chatbot", icon: Bot },
  { id: "consultant", label: "Business Consultant", icon: Sparkles },
  { id: "quote", label: "AI Quote Generator", icon: FileText },
  { id: "audit", label: "Website SEO Audit", icon: Globe },
  { id: "content", label: "Content Generator", icon: FileText },
  { id: "marketing", label: "Marketing Assistant", icon: Megaphone },
  { id: "lead_score", label: "AI Lead Scoring", icon: Target },
  { id: "roi", label: "ROI Calculator", icon: Calculator },
];

export default function AIStudioPage() {
  const { lang } = useI18n();
  const { currency, formatAmount } = useCurrency();
  const [active, setActive] = useState<ToolId>("chatbot");
  const [aiStatus, setAiStatus] = useState<{ gemini_configured: boolean; model: string; note: string } | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  // Chat state
  const [chatInput, setChatInput] = useState("");
  const [messages, setMessages] = useState<{ role: string; content: string }[]>([]);
  const [convId, setConvId] = useState<number | null>(null);

  // Quote state
  const [quoteForm, setQuoteForm] = useState({ project_title: "", services: "AI Automation Systems, n8n Workflow Engineering", requirements: "" });
  const [quoteRes, setQuoteRes] = useState<any>(null);

  // Audit state
  const [auditUrl, setAuditUrl] = useState("https://example.com");
  const [auditRes, setAuditRes] = useState<any>(null);

  // Content state
  const [contentForm, setContentForm] = useState({ content_type: "social_post", topic: "", audience: "Founders & Growth Leaders", tone: "Crisp & Authoritative" });
  const [contentRes, setContentRes] = useState<any>(null);

  // Lead score state
  const [leadForm, setLeadForm] = useState({ email: "", company: "", phone: "", website: "", budget_range: "2,50,000+", service_interest: "AI Automation Systems", marketing_consent: true });
  const [leadRes, setLeadRes] = useState<any>(null);

  // ROI state
  const [roiForm, setRoiForm] = useState({ monthly_leads: 200, avg_deal_value: 50000, current_conversion_rate: 3, hours_saved_per_week: 12, hourly_cost: 900, projected_lift_percent: 25, monthly_service_cost: 59999 });
  const [roiRes, setRoiRes] = useState<any>(null);

  useEffect(() => {
    apiFetch("/ai/status", {}, false).then(setAiStatus).catch(() => {});
  }, []);

  const runChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim()) return;
    setError("");
    setLoading(true);
    const toolType = active === "consultant" || active === "marketing" ? active : "chatbot";
    setMessages((m) => [...m, { role: "user", content: chatInput }]);
    const sent = chatInput;
    setChatInput("");
    try {
      const res = await apiFetch("/ai/chat", {
        method: "POST",
        body: JSON.stringify({ message: sent, tool_type: toolType, language: lang, session_key: `studio-${toolType}`, conversation_id: convId }),
      });
      setConvId(res.conversation_id);
      if (!res.configured) setError(res.error);
      else setMessages((m) => [...m, { role: "assistant", content: res.reply }]);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const clearHistory = async () => {
    if (convId) {
      await apiFetch(`/ai/history/${convId}?session_key=studio-${active}`, { method: "DELETE" }).catch(() => {});
    }
    setConvId(null);
    setMessages([]);
  };

  const runQuote = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch("/ai/quote-generator", {
        method: "POST",
        body: JSON.stringify({
          project_title: quoteForm.project_title,
          services: quoteForm.services.split(",").map((s) => s.trim()).filter(Boolean),
          requirements: quoteForm.requirements,
          currency,
          language: lang,
        }),
      });
      if (!res.configured) setError(res.error);
      setQuoteRes(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runAudit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      setAuditRes(await apiFetch("/ai/website-audit", { method: "POST", body: JSON.stringify({ url: auditUrl, language: lang }) }));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runContent = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch("/ai/content-generator", { method: "POST", body: JSON.stringify({ ...contentForm, language: lang }) });
      if (!res.configured) setError(res.error);
      setContentRes(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runLeadScore = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      setLeadRes(await apiFetch("/ai/lead-scoring", { method: "POST", body: JSON.stringify({ ...leadForm, language: lang }) }));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runRoi = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      setRoiRes(await apiFetch("/ai/roi-calculator", { method: "POST", body: JSON.stringify({ ...roiForm, currency }) }));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="section-container py-16">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <PageHeader
          eyebrow="Google Gemini Powered Suite"
          title="AIVORYX AI Studio"
          subtitle="All AI calls run securely through FastAPI. Draft quotes require Super Admin approval before becoming binding offers."
        />
        {aiStatus && (
          <GlassCard className="!p-4 text-xs max-w-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold">Gemini API Status</span>
              <StatusBadge status={aiStatus.gemini_configured ? "active" : "unconfigured"} />
            </div>
            <p className="mt-1.5 opacity-70">{aiStatus.note}</p>
          </GlassCard>
        )}
      </div>

      <div className="mb-6 flex flex-wrap gap-2">
        {TOOLS.map((tool) => {
          const Icon = tool.icon;
          return (
            <button
              key={tool.id}
              type="button"
              onClick={() => {
                setActive(tool.id);
                setError("");
                setMessages([]);
                setConvId(null);
              }}
              className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                active === tool.id ? "bg-gradient-to-r from-cyan-500 to-violet-600 text-white" : "glass opacity-80 hover:opacity-100"
              }`}
            >
              <Icon className="h-3.5 w-3.5" /> {tool.label}
            </button>
          );
        })}
      </div>

      <ErrorBanner message={error} />

      <GlassCard className="mt-4 p-6 sm:p-8">
        {(active === "chatbot" || active === "consultant" || active === "marketing") && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-xl font-bold capitalize">{active} Assistant ({lang.toUpperCase()})</h2>
              <button type="button" onClick={clearHistory} className="btn-secondary !py-1.5 !px-3 !text-xs">
                <Trash2 className="h-3.5 w-3.5" /> Clear Chat
              </button>
            </div>
            <div className="min-h-[260px] max-h-[420px] overflow-y-auto space-y-3 rounded-xl border border-slate-500/15 p-4">
              {messages.length === 0 && <p className="text-sm opacity-65">Start a conversation in English, Hindi, or Gujarati.</p>}
              {messages.map((m, i) => (
                <div key={i} className={`max-w-[85%] rounded-xl p-3 text-sm whitespace-pre-wrap ${m.role === "user" ? "ml-auto bg-gradient-to-r from-cyan-600 to-violet-600 text-white" : "bg-white/5 border border-slate-500/20"}`}>
                  {m.content}
                </div>
              ))}
            </div>
            <form onSubmit={runChat} className="flex gap-2">
              <input className="input-field" placeholder="Describe your business goal or question..." value={chatInput} onChange={(e) => setChatInput(e.target.value)} />
              <button type="submit" disabled={loading} className="btn-primary shrink-0">{loading ? "Sending..." : "Send"}</button>
            </form>
          </div>
        )}

        {active === "quote" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <form onSubmit={runQuote} className="space-y-4">
              <h2 className="font-display text-xl font-bold">AI Draft Quote Generator ({currency})</h2>
              <p className="text-xs opacity-70">Generated estimates are saved as <code>draft_estimate</code> and require Admin approval before becoming final offers.</p>
              <input required placeholder="Project Title" className="input-field" value={quoteForm.project_title} onChange={(e) => setQuoteForm({ ...quoteForm, project_title: e.target.value })} />
              <input required placeholder="Services (comma-separated)" className="input-field" value={quoteForm.services} onChange={(e) => setQuoteForm({ ...quoteForm, services: e.target.value })} />
              <textarea required rows={4} placeholder="Describe scope, integrations, users, and target timeline..." className="input-field" value={quoteForm.requirements} onChange={(e) => setQuoteForm({ ...quoteForm, requirements: e.target.value })} />
              <button type="submit" disabled={loading} className="btn-primary">{loading ? "Generating..." : "Generate Draft Estimate"}</button>
            </form>
            <div className="rounded-xl border border-slate-500/20 p-5 text-sm whitespace-pre-wrap">
              {quoteRes?.estimate_markdown ? quoteRes.estimate_markdown : quoteRes?.note || "Draft quote output will appear here."}
            </div>
          </div>
        )}

        {active === "audit" && (
          <div className="space-y-5">
            <form onSubmit={runAudit} className="flex flex-wrap gap-3">
              <input required className="input-field flex-1 min-w-[240px]" placeholder="https://yourwebsite.com" value={auditUrl} onChange={(e) => setAuditUrl(e.target.value)} />
              <button type="submit" disabled={loading} className="btn-primary">{loading ? "Auditing..." : "Run Technical SEO Audit"}</button>
            </form>
            {auditRes && (
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-slate-500/20 p-4 text-xs space-y-1.5">
                  <div className="font-semibold text-electric text-sm mb-2">Fetched Technical Signals</div>
                  {Object.entries(auditRes.technical_signals || {}).map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-4 border-b border-slate-500/10 py-1">
                      <span className="opacity-65">{k}</span>
                      <span className="font-mono text-right break-all">{String(v)}</span>
                    </div>
                  ))}
                </div>
                <div className="rounded-xl border border-slate-500/20 p-4 text-sm whitespace-pre-wrap">
                  <div className="font-semibold text-electric mb-2">Gemini AI Recommendations</div>
                  {auditRes.ai_recommendations || auditRes.ai_note || "Configure GEMINI_API_KEY to add AI narrative recommendations on top of real fetched signals."}
                </div>
              </div>
            )}
          </div>
        )}

        {active === "content" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <form onSubmit={runContent} className="space-y-3">
              <h2 className="font-display text-xl font-bold">AI Content Generator ({lang.toUpperCase()})</h2>
              <select className="input-field" value={contentForm.content_type} onChange={(e) => setContentForm({ ...contentForm, content_type: e.target.value })}>
                <option value="social_post" className="text-black">Social Media Post</option>
                <option value="blog" className="text-black">Blog Outline / Article</option>
                <option value="ad_copy" className="text-black">Ad Copy</option>
                <option value="email" className="text-black">Marketing Email</option>
                <option value="whatsapp" className="text-black">Opt-In WhatsApp Template</option>
              </select>
              <input required placeholder="Topic or Offer" className="input-field" value={contentForm.topic} onChange={(e) => setContentForm({ ...contentForm, topic: e.target.value })} />
              <input placeholder="Target Audience" className="input-field" value={contentForm.audience} onChange={(e) => setContentForm({ ...contentForm, audience: e.target.value })} />
              <input placeholder="Tone" className="input-field" value={contentForm.tone} onChange={(e) => setContentForm({ ...contentForm, tone: e.target.value })} />
              <button type="submit" disabled={loading} className="btn-primary">{loading ? "Writing..." : "Generate Content"}</button>
            </form>
            <div className="rounded-xl border border-slate-500/20 p-5 text-sm whitespace-pre-wrap">
              {contentRes?.content || "Generated marketing copy will appear here."}
            </div>
          </div>
        )}

        {active === "lead_score" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <form onSubmit={runLeadScore} className="space-y-3">
              <h2 className="font-display text-xl font-bold">AI & Deterministic Lead Scoring</h2>
              <input required type="email" placeholder="Lead Email" className="input-field" value={leadForm.email} onChange={(e) => setLeadForm({ ...leadForm, email: e.target.value })} />
              <input placeholder="Company" className="input-field" value={leadForm.company} onChange={(e) => setLeadForm({ ...leadForm, company: e.target.value })} />
              <input placeholder="Phone" className="input-field" value={leadForm.phone} onChange={(e) => setLeadForm({ ...leadForm, phone: e.target.value })} />
              <input placeholder="Website" className="input-field" value={leadForm.website} onChange={(e) => setLeadForm({ ...leadForm, website: e.target.value })} />
              <input placeholder="Budget Range" className="input-field" value={leadForm.budget_range} onChange={(e) => setLeadForm({ ...leadForm, budget_range: e.target.value })} />
              <button type="submit" disabled={loading} className="btn-primary">{loading ? "Scoring..." : "Score Lead"}</button>
            </form>
            <div className="rounded-xl border border-slate-500/20 p-5 space-y-3 text-sm">
              {leadRes ? (
                <>
                  <div className="flex items-center justify-between">
                    <span className="font-display text-3xl font-bold text-electric">{leadRes.score}/100</span>
                    <StatusBadge status={leadRes.tier} />
                  </div>
                  <div className="text-xs opacity-70">Method: {leadRes.scoring_method}</div>
                  <pre className="rounded-lg bg-slate-950/50 p-3 text-xs overflow-x-auto">{JSON.stringify(leadRes.breakdown, null, 2)}</pre>
                  {leadRes.ai_insight && <p className="whitespace-pre-wrap opacity-85">{leadRes.ai_insight}</p>}
                </>
              ) : (
                <p className="opacity-65">Score any prospect instantly using transparent deterministic weights plus optional Gemini enrichment.</p>
              )}
            </div>
          </div>
        )}

        {active === "roi" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <form onSubmit={runRoi} className="grid gap-3 sm:grid-cols-2">
              {Object.entries(roiForm).map(([k, v]) => (
                <div key={k}>
                  <label className="mb-1 block text-xs opacity-70 capitalize">{k.replace(/_/g, " ")}</label>
                  <input type="number" className="input-field" value={v} onChange={(e) => setRoiForm({ ...roiForm, [k]: Number(e.target.value) })} />
                </div>
              ))}
              <button type="submit" disabled={loading} className="btn-primary sm:col-span-2">{loading ? "Computing..." : "Compute ROI"}</button>
            </form>
            <div className="rounded-xl border border-slate-500/20 p-5 text-sm space-y-2">
              {roiRes ? (
                <>
                  <div className="flex justify-between"><span>Net Monthly Gain</span><strong className="text-emerald-400">{formatAmount(roiRes.net_monthly_gain, roiRes.currency)}</strong></div>
                  <div className="flex justify-between"><span>Annual Net Gain</span><strong>{formatAmount(roiRes.annual_net_gain, roiRes.currency)}</strong></div>
                  <div className="flex justify-between"><span>Estimated ROI</span><strong className="text-electric">{roiRes.roi_percent}%</strong></div>
                  <div className="flex justify-between"><span>Payback Period</span><strong>{roiRes.payback_months} months</strong></div>
                  <p className="pt-2 text-xs opacity-65 italic">{roiRes.disclaimer}</p>
                </>
              ) : (
                <p className="opacity-65">Compute exact ROI projections from your business metrics.</p>
              )}
            </div>
          </div>
        )}
      </GlassCard>
    </div>
  );
}
