"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { BlogPost } from "@/types";
import { ErrorBanner, GlassCard, LoadingState } from "@/components/ui/Primitives";

export default function BlogDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const [post, setPost] = useState<BlogPost | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!slug) return;
    apiFetch<BlogPost>(`/public/blog/${slug}`, {}, false)
      .then(setPost)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [slug]);

  if (loading) return <div className="section-container py-16"><LoadingState /></div>;
  if (error || !post) return <div className="section-container py-16"><ErrorBanner message={error || "Article not found"} /></div>;

  return (
    <article className="section-container max-w-4xl py-16">
      <Link href="/blog" className="mb-6 inline-flex items-center gap-2 text-sm opacity-75 hover:text-electric">
        <ArrowLeft className="h-4 w-4" /> Back to Blog
      </Link>
      <p className="text-xs font-semibold uppercase tracking-widest text-electric">{post.category}</p>
      <h1 className="mt-2 font-display text-3xl font-bold sm:text-5xl">{post.title}</h1>
      <div className="mt-3 flex flex-wrap gap-3 text-xs opacity-65">
        <span>{post.author_name}</span>
        <span>·</span>
        <span>{post.read_time_minutes} min read</span>
      </div>
      <GlassCard className="mt-8 p-8 space-y-4 leading-relaxed text-sm sm:text-base">
        {post.content.split("\n\n").map((block, i) =>
          block.startsWith("## ") ? (
            <h2 key={i} className="pt-3 font-display text-xl font-bold text-electric">{block.replace("## ", "")}</h2>
          ) : (
            <p key={i} className="opacity-85 whitespace-pre-wrap">{block}</p>
          )
        )}
      </GlassCard>
    </article>
  );
}
