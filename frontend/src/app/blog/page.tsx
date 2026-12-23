"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { BlogPost } from "@/types";
import { EmptyState, GlassCard, LoadingState, PageHeader } from "@/components/ui/Primitives";

export default function BlogPage() {
  const [posts, setPosts] = useState<BlogPost[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<BlogPost[]>("/public/blog", {}, false)
      .then(setPosts)
      .catch(() => setPosts([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="section-container py-16">
      <PageHeader
        eyebrow="Engineering & Growth Insights"
        title="AIVORYX Blog"
        subtitle="Practical technical guides on HMAC-secured n8n webhooks, approval-gated AI workflows, SEO, and dual-currency billing."
      />
      {loading ? (
        <LoadingState />
      ) : posts.length === 0 ? (
        <EmptyState title="No articles yet" description="Articles will appear here once published." />
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {posts.map((post) => (
            <Link key={post.slug} href={`/blog/${post.slug}`} className="block h-full">
              <GlassCard className="flex h-full flex-col justify-between transition hover:border-cyan-400/50">
                <div>
                  <div className="flex items-center justify-between text-xs opacity-65">
                    <span className="font-semibold text-electric">{post.category}</span>
                    <span>{post.read_time_minutes} min read</span>
                  </div>
                  <h2 className="mt-3 font-display text-xl font-semibold">{post.title}</h2>
                  <p className="mt-2 text-sm opacity-75">{post.excerpt}</p>
                </div>
                <div className="mt-5 flex flex-wrap gap-1.5 border-t border-slate-500/15 pt-3 text-[11px] opacity-70">
                  {post.tags.map((tag) => (
                    <span key={tag} className="rounded border border-slate-500/20 px-2 py-0.5">#{tag}</span>
                  ))}
                </div>
              </GlassCard>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
