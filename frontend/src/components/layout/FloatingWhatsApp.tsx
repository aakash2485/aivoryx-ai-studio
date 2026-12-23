"use client";

import Link from "next/link";
import { MessageCircle } from "lucide-react";

export default function FloatingWhatsApp() {
  const number = (process.env.NEXT_PUBLIC_WHATSAPP_NUMBER || "").replace(/[^\d]/g, "");
  const href = number
    ? `https://wa.me/${number}?text=${encodeURIComponent("Hello AIVORYX AI STUDIO, I would like to discuss AI automation services.")}`
    : "/contact?source=whatsapp_fallback";

  return (
    <Link
      href={href}
      target={number ? "_blank" : undefined}
      rel={number ? "noopener noreferrer" : undefined}
      aria-label={number ? "Chat on WhatsApp" : "Contact AIVORYX Support"}
      title={number ? "WhatsApp Support" : "Set NEXT_PUBLIC_WHATSAPP_NUMBER to enable direct WhatsApp link"}
      className="fixed bottom-5 left-5 z-40 flex h-12 w-12 items-center justify-center rounded-full bg-emerald-500 text-white shadow-lg transition-transform hover:scale-105"
    >
      <MessageCircle className="h-6 w-6" />
    </Link>
  );
}
