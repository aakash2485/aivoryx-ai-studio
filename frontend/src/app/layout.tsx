import type { Metadata } from "next";
import Script from "next/script";
import Providers from "@/components/layout/Providers";
import "./globals.css";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
const GA_ID = process.env.NEXT_PUBLIC_GA_MEASUREMENT_ID || "";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "AIVORYX AI STUDIO — Automate Smarter. Market Better. Grow Faster.",
    template: "%s | AIVORYX AI STUDIO",
  },
  description:
    "AI marketing, n8n workflow automation, custom AI agents, WhatsApp chatbots, SEO, Next.js web & app development for Indian and international businesses.",
  keywords: [
    "AI automation",
    "n8n workflows",
    "AI agents",
    "WhatsApp chatbot",
    "digital marketing automation",
    "Google Gemini AI",
    "custom software development",
    "AIVORYX AI STUDIO",
  ],
  openGraph: {
    type: "website",
    title: "AIVORYX AI STUDIO — Automate Smarter. Market Better. Grow Faster.",
    description: "Production-grade AI automation, marketing systems, and full-stack software for global growth.",
    url: SITE_URL,
    siteName: "AIVORYX AI STUDIO",
  },
  twitter: {
    card: "summary_large_image",
    title: "AIVORYX AI STUDIO",
    description: "Automate Smarter. Market Better. Grow Faster.",
  },
};

const jsonLd = {
  "@context": "https://schema.org",
  "@type": "Organization",
  name: "AIVORYX AI STUDIO",
  slogan: "Automate Smarter. Market Better. Grow Faster.",
  url: SITE_URL,
  description: "AI marketing, n8n automation, AI agents, and custom software engineering studio.",
  areaServed: ["IN", "US", "GB", "AE", "SG", "AU"],
  availableLanguage: ["English", "Hindi", "Gujarati"],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <head>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
        />
      </head>
      <body>
        {GA_ID && (
          <>
            <Script src={`https://www.googletagmanager.com/gtag/js?id=${GA_ID}`} strategy="afterInteractive" />
            <Script id="ga-init" strategy="afterInteractive">
              {`window.dataLayer = window.dataLayer || []; function gtag(){dataLayer.push(arguments);} gtag('js', new Date()); gtag('config', '${GA_ID}');`}
            </Script>
          </>
        )}
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
