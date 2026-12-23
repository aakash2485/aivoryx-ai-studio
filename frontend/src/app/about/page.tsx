import Link from "next/link";
import { ShieldCheck, Globe2, Cpu, Users } from "lucide-react";
import { GlassCard, PageHeader } from "@/components/ui/Primitives";

export const metadata = {
  title: "About Us",
  description: "Learn about AIVORYX AI STUDIO's mission, engineering philosophy, and global automation capabilities.",
};

export default function AboutPage() {
  return (
    <div className="section-container py-16">
      <PageHeader
        eyebrow="About AIVORYX AI STUDIO"
        title="Engineering Practical AI & Automation Systems"
        subtitle="Automate Smarter. Market Better. Grow Faster. We partner with Indian and international businesses to replace manual bottlenecks with transparent, secure, production-ready systems."
      />
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        {[
          { icon: Cpu, title: "AI-First Architecture", desc: "Google Gemini agents paired with deterministic calculators, human approvals, and audit trails." },
          { icon: Globe2, title: "India & Global Ready", desc: "Dual currency (INR / USD), international timezone booking, and EN / HI / GU interfaces." },
          { icon: ShieldCheck, title: "Security & Consent", desc: "Bcrypt passwords, Fernet field encryption, HMAC webhooks, and strict opt-in unsubscribe compliance." },
          { icon: Users, title: "Full Ownership", desc: "Clean FastAPI, Next.js, PostgreSQL, Docker, and exportable n8n workflows with documentation." },
        ].map((item) => (
          <GlassCard key={item.title}>
            <item.icon className="mb-3 h-6 w-6 text-electric" />
            <h2 className="font-display text-lg font-semibold">{item.title}</h2>
            <p className="mt-2 text-sm opacity-75">{item.desc}</p>
          </GlassCard>
        ))}
      </div>
      <GlassCard className="mt-10 p-8">
        <h2 className="font-display text-2xl font-bold">Our Transparency Commitment</h2>
        <p className="mt-3 max-w-3xl text-sm leading-relaxed opacity-80">
          AIVORYX AI STUDIO never fabricates client testimonials, inflated metrics, or unverified integration claims.
          Portfolio architectures and case-study blueprints are explicitly marked as reference scopes, AI-generated quotations always require human admin approval, and payment statuses change exclusively after verified webhook signatures.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/book" className="btn-primary">Book a Strategy Call</Link>
          <Link href="/services" className="btn-secondary">Explore Our Services</Link>
        </div>
      </GlassCard>
    </div>
  );
}
