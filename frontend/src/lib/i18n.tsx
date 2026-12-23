"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import type { Language } from "@/types";

const dict: Record<Language, Record<string, string>> = {
  en: {
    brand: "AIVORYX AI STUDIO",
    tagline: "Automate Smarter. Market Better. Grow Faster.",
    nav_home: "Home",
    nav_services: "Services",
    nav_ai_studio: "AI Studio",
    nav_portfolio: "Portfolio",
    nav_blog: "Blog",
    nav_book: "Book Meeting",
    nav_contact: "Contact",
    nav_login: "Sign In",
    nav_dashboard: "Dashboard",
    hero_eyebrow: "AI Marketing & Business Automation Platform",
    hero_title: "Build Autonomous Systems That Scale Revenue Worldwide",
    hero_subtitle:
      "We unite Google Gemini AI agents, HMAC-secured n8n workflows, high-converting web platforms, and manual dual-currency invoicing for ambitious teams in India and globally.",
    cta_demo: "Try Free AI Demo",
    cta_book: "Book Strategy Call",
    cta_services: "Explore Services",
    services_heading: "Full-Stack AI, Automation & Digital Services",
    services_sub: "From n8n workflows and WhatsApp assistants to custom Next.js + FastAPI software engineered for reliability.",
    footer_note: "Serving Indian & International Businesses with English, Hindi & Gujarati support.",
  },
  hi: {
    brand: "AIVORYX AI STUDIO",
    tagline: "बेहतर ऑटोमेशन। स्मार्ट मार्केटिंग। तेज़ विकास।",
    nav_home: "होम",
    nav_services: "सेवाएं",
    nav_ai_studio: "एआई स्टूडियो",
    nav_portfolio: "पोर्टफोलियो",
    nav_blog: "ब्लॉग",
    nav_book: "मीटिंग बुक करें",
    nav_contact: "संपर्क",
    nav_login: "लॉग इन",
    nav_dashboard: "डैशबोर्ड",
    hero_eyebrow: "एआई मार्केटिंग और बिज़नेस ऑटोमेशन प्लेटफॉर्म",
    hero_title: "अपने बिज़नेस के लिए स्वायत्त एआई सिस्टम बनाएं",
    hero_subtitle:
      "हम भारत और दुनिया भर की कंपनियों के लिए Google Gemini एआई एजेंट, सुरक्षित n8n वर्कफ़्लो, आधुनिक वेबसाइट और मैन्युअल डुअल-मुद्रा इनवॉयसिंग तैयार करते हैं।",
    cta_demo: "मुफ़्त एआई डेमो देखें",
    cta_book: "मीटिंग बुक करें",
    cta_services: "सेवाएं देखें",
    services_heading: "फुल-स्टैक एआई, ऑटोमेशन और डिजिटल सेवाएं",
    services_sub: "n8n वर्कफ़्लो और WhatsApp चैटबॉट से लेकर कस्टम Next.js + FastAPI सॉफ़्टवेयर तक।",
    footer_note: "भारत और अंतर्राष्ट्रीय ग्राहकों के लिए अंग्रेज़ी, हिंदी और गुजराती में समर्थन।",
  },
  gu: {
    brand: "AIVORYX AI STUDIO",
    tagline: "સ્માર્ટ ઓટોમેશન. બહેતર માર્કેટિંગ. ઝડપી વૃદ્ધિ.",
    nav_home: "હોમ",
    nav_services: "સેવાઓ",
    nav_ai_studio: "એઆઈ સ્ટુડિયો",
    nav_portfolio: "પોર્ટફોલિયો",
    nav_blog: "બ્લોગ",
    nav_book: "મીટિંગ બુક કરો",
    nav_contact: "સંપર્ક",
    nav_login: "સાઇન ઇન",
    nav_dashboard: "ડેશબોર્ડ",
    hero_eyebrow: "એઆઈ માર્કેટિંગ અને બિઝનેસ ઓટોમેશન પ્લેટફોર્મ",
    hero_title: "તમારા બિઝનેસ માટે સ્માર્ટ એઆઈ સિસ્ટમ્સ બનાવો",
    hero_subtitle:
      "ભારત અને વિશ્વભરના બિઝનેસ માટે Google Gemini એઆઈ એજન્ટ્સ, સુરક્ષિત n8n વર્કફ્લો, મોર્ડન વેબસાઇટ અને મેન્યુઅલ ડ્યુઅલ-કરન્સી ઇનવૉઇસિંગ.",
    cta_demo: "ફ્રી એઆઈ ડેમો",
    cta_book: "મીટિંગ બુક કરો",
    cta_services: "સેવાઓ જુઓ",
    services_heading: "ફુલ-સ્ટેક એઆઈ, ઓટોમેશન અને ડિજિટલ સેવાઓ",
    services_sub: "n8n વર્કફ્લો અને WhatsApp ચેટબોટથી લઈને કસ્ટમ સોફ્ટવેર ડેવલપમેન્ટ સુધી.",
    footer_note: "ભારતીય અને આંતરરાષ્ટ્રીય ગ્રાહકો માટે અંગ્રેજી, હિન્દી અને ગુજરાતી ભાષામાં સપોર્ટ.",
  },
};

interface I18nCtx {
  lang: Language;
  setLang: (l: Language) => void;
  t: (key: string) => string;
}

const I18nContext = createContext<I18nCtx>({
  lang: "en",
  setLang: () => {},
  t: (k) => dict.en[k] || k,
});

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Language>("en");

  useEffect(() => {
    const saved = localStorage.getItem("aivoryx_lang") as Language | null;
    if (saved && ["en", "hi", "gu"].includes(saved)) {
      setLangState(saved);
    }
  }, []);

  const setLang = (l: Language) => {
    setLangState(l);
    localStorage.setItem("aivoryx_lang", l);
    document.documentElement.lang = l;
  };

  const t = (key: string) => dict[lang]?.[key] || dict.en[key] || key;

  return <I18nContext.Provider value={{ lang, setLang, t }}>{children}</I18nContext.Provider>;
}

export const useI18n = () => useContext(I18nContext);
