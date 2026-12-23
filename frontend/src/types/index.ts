export type UserRole = "super_admin" | "client" | "employee";
export type Language = "en" | "hi" | "gu";
export type Currency = "INR" | "USD";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  company?: string | null;
  phone?: string | null;
  country?: string | null;
  preferred_language: Language;
  preferred_currency: Currency;
  timezone: string;
  avatar_url?: string | null;
  job_title?: string | null;
  bio?: string | null;
  is_active: boolean;
  is_email_verified: boolean;
  tax_id_masked?: string | null;
}

export interface ServiceItem {
  id: number;
  slug: string;
  name: string;
  category: string;
  short_description: string;
  full_description: string;
  icon: string;
  features: string[];
  deliverables: string[];
  delivery_timeline: string;
  demo_type?: string | null;
  is_featured?: boolean;
}

export interface PortfolioItem {
  id: number;
  slug: string;
  title: string;
  category: string;
  summary: string;
  tech_stack: string[];
  architecture_notes?: string | null;
  is_blueprint: boolean;
}

export interface CaseStudy {
  id: number;
  slug: string;
  title: string;
  industry: string;
  challenge: string;
  solution: string;
  stack_used: string[];
  expected_outcomes: string[];
  is_blueprint: boolean;
}

export interface BlogPost {
  id: number;
  slug: string;
  title: string;
  excerpt: string;
  content: string;
  category: string;
  tags: string[];
  author_name: string;
  read_time_minutes: number;
  published_at?: string | null;
}

export interface FAQItem {
  id: number;
  category: string;
  question: string;
  answer: string;
}

export interface Lead {
  id: number;
  name: string;
  email: string;
  phone?: string | null;
  company?: string | null;
  website?: string | null;
  country: string;
  source: string;
  service_interest?: string | null;
  budget_range?: string | null;
  estimated_value: number;
  currency: string;
  stage: string;
  lead_score: number;
  score_breakdown: Record<string, number>;
  assigned_to_id?: number | null;
  referral_code?: string | null;
  referred_by?: string | null;
  notes: string;
  marketing_consent: boolean;
  is_duplicate_flagged: boolean;
  created_at?: string | null;
}
