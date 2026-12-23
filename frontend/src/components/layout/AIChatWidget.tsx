"use client";

import React, { useEffect, useState } from "react";
import { Bot, Send, Trash2, X } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

interface Msg {
  role: "user" | "assistant";
  content: string;
}

export default function AIChatWidget() {
  const { lang } = useI18n();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [sessionKey, setSessionKey] = useState("widget-session");
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let key = localStorage.getItem("aivoryx_chat_session");
    if (!key) {
      key = `sess-${Math.random().toString(36).slice(2, 11)}`;
      localStorage.setItem("aivoryx_chat_session", key);
    }
    setSessionKey(key);
  }, []);

  const loadHistory = async () => {
    try {
      const list = await apiFetch<any[]>(`/ai/history?session_key=${encodeURIComponent(sessionKey)}&tool_type=chatbot`);
      if (list.length > 0) {
        setConversationId(list[0].id);
        setMessages(list[0].messages.map((m: any) => ({ role: m.role, content: m.content })));
      }
    } catch {
      // Ignore if backend unavailable
    }
  };

  useEffect(() => {
    if (open && messages.length === 0) loadHistory();
  }, [open]);

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    setNotice(null);
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);
    try {
      const res = await apiFetch("/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          message: text,
          session_key: sessionKey,
          tool_type: "chatbot",
          language: lang,
          conversation_id: conversationId,
        }),
      });
      setConversationId(res.conversation_id);
      if (!res.configured) {
        setNotice(res.error || "Gemini API is not configured yet.");
      } else if (res.reply) {
        setMessages((prev) => [...prev, { role: "assistant", content: res.reply }]);
      }
    } catch (err: any) {
      setNotice(err.message || "Unable to reach AI backend.");
    } finally {
      setLoading(false);
    }
  };

  const clearChat = async () => {
    if (conversationId) {
      try {
        await apiFetch(`/ai/history/${conversationId}?session_key=${encodeURIComponent(sessionKey)}`, {
          method: "DELETE",
        });
      } catch {
        // ignore
      }
    }
    setConversationId(null);
    setMessages([]);
    setNotice(null);
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-label="Open 24/7 AI Assistant"
        className="fixed bottom-5 right-5 z-40 flex h-12 items-center gap-2 rounded-full bg-gradient-to-r from-cyan-500 to-violet-600 px-4 text-sm font-semibold text-white shadow-neon transition-transform hover:scale-105"
      >
        <Bot className="h-5 w-5" />
        <span className="hidden sm:inline">AI Assistant</span>
      </button>

      {open && (
        <div className="fixed bottom-20 right-5 z-50 flex h-[480px] w-[350px] max-w-[calc(100vw-2.5rem)] flex-col overflow-hidden rounded-2xl glass-strong text-white shadow-2xl">
          <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
            <div className="flex items-center gap-2">
              <Bot className="h-5 w-5 text-electric" />
              <div>
                <div className="text-sm font-semibold">AIVORYX AI</div>
                <div className="text-[11px] opacity-65">Multilingual ({lang.toUpperCase()}) · Gemini</div>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button type="button" onClick={clearChat} title="Clear chat history" className="rounded-lg p-1.5 hover:bg-white/10">
                <Trash2 className="h-4 w-4 opacity-75" />
              </button>
              <button type="button" onClick={() => setOpen(false)} aria-label="Close chat" className="rounded-lg p-1.5 hover:bg-white/10">
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto p-4 text-sm">
            {messages.length === 0 && (
              <p className="rounded-xl border border-white/10 bg-white/5 p-3 text-xs leading-relaxed opacity-80">
                Ask about our AI automation, n8n workflows, custom quotes, services, or booking a call. Responses are generated via Google Gemini when <code>GEMINI_API_KEY</code> is configured.
              </p>
            )}
            {messages.map((m, i) => (
              <div
                key={i}
                className={`max-w-[88%] rounded-xl px-3 py-2 whitespace-pre-wrap ${
                  m.role === "user"
                    ? "ml-auto bg-gradient-to-r from-cyan-600 to-violet-600 text-white"
                    : "bg-white/10 text-slate-100"
                }`}
              >
                {m.content}
              </div>
            ))}
            {loading && <div className="text-xs opacity-60">Thinking...</div>}
            {notice && (
              <div className="rounded-xl border border-amber-400/30 bg-amber-500/10 p-2.5 text-xs text-amber-200">
                {notice}
              </div>
            )}
          </div>

          <form onSubmit={sendMessage} className="flex items-center gap-2 border-t border-white/10 p-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask AIVORYX AI..."
              className="flex-1 rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-sm text-white placeholder-white/40 outline-none focus:border-cyan-400"
            />
            <button
              type="submit"
              disabled={loading}
              aria-label="Send message"
              className="flex h-9 w-9 items-center justify-center rounded-xl bg-cyan-500 text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      )}
    </>
  );
}
