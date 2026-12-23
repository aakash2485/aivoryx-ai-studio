from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.security import hash_password
from app.models.automation import AutomationWorkflow
from app.models.service import BlogPost, CaseStudy, FAQ, PortfolioItem, Service
from app.models.user import User


SERVICES_SEED = [
    {
        "slug": "ai-automation",
        "name": "AI Automation Systems",
        "category": "AI & Automation",
        "short_description": "Eliminate repetitive manual tasks with end-to-end AI pipelines connecting your CRM, email, spreadsheets, and operations.",
        "full_description": "We architect resilient AI automation pipelines that capture data, classify requests, summarize documents, route approvals, and synchronize business apps around the clock—built with full auditability and human-in-the-loop controls.",
        "icon": "cpu",
        "features": ["Process discovery & automation mapping", "AI classification & data extraction", "Human-in-the-loop approval queues", "Error alerting & execution audit logs"],
        "deliverables": ["Architecture blueprint", "Production workflows", "Monitoring dashboard", "Team handover docs"],
        "delivery_timeline": "1–3 weeks",
        "demo_type": "workflow",
        "sort_order": 1,
    },
    {
        "slug": "n8n-workflows",
        "name": "n8n Workflow Engineering",
        "category": "AI & Automation",
        "short_description": "Self-hosted, HMAC-secured n8n workflows automating leads, WhatsApp, invoices, reminders, and reporting with zero vendor lock-in.",
        "full_description": "Deploy self-hosted n8n on Docker or Railway with version-controlled JSON templates, signed webhook authentication, retry handling, and consent-compliant messaging across your marketing and ops stack.",
        "icon": "workflow",
        "features": ["HMAC-authenticated webhooks", "12+ core business workflow templates", "Consent & unsubscribe gating", "Retry & dead-letter error handling"],
        "deliverables": ["Self-hosted n8n setup", "Exportable JSON workflows", "Credential wiring guide", "Runbook"],
        "delivery_timeline": "1–2 weeks",
        "demo_type": "workflow",
        "sort_order": 2,
    },
    {
        "slug": "ai-agents",
        "name": "Custom AI Agents",
        "category": "AI & Automation",
        "short_description": "Autonomous, tool-using Gemini AI agents for sales qualification, research, customer support, and internal knowledge ops.",
        "full_description": "We engineer domain-specific AI agents with structured tool calling, retrieval over your documentation, guardrails against hallucinations, and role-aware escalation to human specialists.",
        "icon": "bot",
        "features": ["Gemini API orchestration", "Multilingual (EN / HI / GU)", "Structured tool calling & RAG", "Escalation & approval guardrails"],
        "deliverables": ["Custom agent backend API", "Embeddable UI widget", "Safety prompt policy", "Evaluation test suite"],
        "delivery_timeline": "2–4 weeks",
        "demo_type": "chatbot",
        "sort_order": 3,
    },
    {
        "slug": "website-development",
        "name": "Website Development",
        "category": "Engineering",
        "short_description": "Ultra-fast Next.js, TypeScript, and Tailwind websites with 3D motion, SEO architecture, multilingual support, and CMS control.",
        "full_description": "Conversion-oriented marketing websites and full-stack web platforms built for Core Web Vitals, accessibility, structured data SEO, multi-currency billing, and seamless CRM lead capture.",
        "icon": "globe",
        "features": ["Next.js App Router & TypeScript", "Framer Motion & Three.js 3D", "Technical SEO, sitemap & JSON-LD", "Dark/light mode & i18n"],
        "deliverables": ["Responsive production website", "Admin CMS endpoints", "CI/CD pipeline", "Deployment docs"],
        "delivery_timeline": "2–5 weeks",
        "demo_type": "audit",
        "sort_order": 4,
    },
    {
        "slug": "mobile-app-development",
        "name": "Mobile App Development",
        "category": "Engineering",
        "short_description": "Cross-platform iOS and Android apps synced directly with your FastAPI backend, notifications, and payment gateways.",
        "full_description": "Ship high-performance mobile applications with secure authentication, offline caching, push notifications, manual invoice workflows, and real-time status tracking for customers or field teams.",
        "icon": "smartphone",
        "features": ["Cross-platform iOS & Android", "JWT & OAuth security", "Push notifications & deep links", "Manual invoice & payment tracking"],
        "deliverables": ["Mobile source repository", "API contract integration", "Test builds", "Store release checklist"],
        "delivery_timeline": "5–10 weeks",
        "demo_type": "workflow",
        "sort_order": 5,
    },
    {
        "slug": "whatsapp-chatbots",
        "name": "WhatsApp Chatbots",
        "category": "Marketing & Growth",
        "short_description": "Opt-in WhatsApp Business Cloud API assistants for instant lead qualification, booking links, order status, and multilingual support.",
        "full_description": "Respond to inquiries in seconds in English, Hindi, or Gujarati using official WhatsApp Business Cloud API webhooks—strictly respecting customer opt-in and instant stop/unsubscribe commands.",
        "icon": "message-circle",
        "features": ["Official Cloud API webhooks", "Opt-in consent tracking", "CRM & booking sync", "Human handoff trigger"],
        "deliverables": ["Webhook integration", "Template message map", "Opt-out compliance flow", "Admin chat logs"],
        "delivery_timeline": "1–2 weeks",
        "demo_type": "chatbot",
        "sort_order": 6,
    },
    {
        "slug": "digital-marketing",
        "name": "Digital Marketing Systems",
        "category": "Marketing & Growth",
        "short_description": "Full-funnel performance marketing, consent-based email journeys, social calendars, and transparent CRM conversion tracking.",
        "full_description": "Connect paid acquisition, organic content, and automated follow-ups directly to pipeline revenue stages so every campaign is measured against real qualified leads and closed deals.",
        "icon": "megaphone",
        "features": ["Funnel & landing page strategy", "Consent-based email nurture", "UTM & referral attribution", "Weekly conversion reporting"],
        "deliverables": ["Campaign playbook", "Email/social templates", "CRM attribution setup", "Analytics dashboard"],
        "delivery_timeline": "Ongoing monthly",
        "demo_type": "content",
        "sort_order": 7,
    },
    {
        "slug": "seo",
        "name": "Technical & AI-Assisted SEO",
        "category": "Marketing & Growth",
        "short_description": "Data-driven technical SEO audits, schema markup, keyword architecture, and multilingual search visibility for global growth.",
        "full_description": "Fix crawlability, metadata, Core Web Vitals, internal linking, and structured data while building authoritative content clusters tailored for Indian and international search intent.",
        "icon": "search",
        "features": ["Automated technical site audits", "JSON-LD structured data", "Multilingual hreflang planning", "Content cluster roadmaps"],
        "deliverables": ["Technical SEO audit report", "Metadata & schema PRs", "Keyword map", "Monthly rank review"],
        "delivery_timeline": "Ongoing monthly",
        "demo_type": "audit",
        "sort_order": 8,
    },
    {
        "slug": "ai-video-creation",
        "name": "AI Video Creation",
        "category": "Creative & Media",
        "short_description": "Scripted product explainers, multilingual ad variations, and social short-form video pipelines assisted by modern AI tools.",
        "full_description": "Accelerate video production for ads, onboarding, and social campaigns with structured scripting, storyboarded scenes, voiceover localization in EN/HI/GU, and brand-safe review cycles.",
        "icon": "video",
        "features": ["Script & hook generation", "Multilingual voice localization", "Aspect ratios for Reels/YouTube", "Human editorial QA"],
        "deliverables": ["Source scripts", "Edited master videos", "Captions (SRT)", "Ad variant pack"],
        "delivery_timeline": "5–10 days",
        "demo_type": "content",
        "sort_order": 9,
    },
    {
        "slug": "custom-software-development",
        "name": "Custom Software Development",
        "category": "Engineering",
        "short_description": "Scalable internal tools, SaaS MVPs, CRMs, client portals, and API platforms engineered with FastAPI, Next.js, and PostgreSQL.",
        "full_description": "From discovery to Dockerized cloud deployment, we build maintainable custom software with role-based access control, encrypted sensitive fields, automated tests, and full source ownership.",
        "icon": "code-2",
        "features": ["FastAPI + PostgreSQL architecture", "RBAC & audit logging", "Docker, CI/CD & migrations", "Automated pytest suites"],
        "deliverables": ["Full source repository", "API documentation", "Automated test suite", "Deployment pipeline"],
        "delivery_timeline": "4–12 weeks",
        "demo_type": "workflow",
        "sort_order": 10,
    },
    {
        "slug": "ai-voice-agents-call-automation",
        "name": "AI Voice Agents & Call Automation",
        "category": "AI & Automation",
        "short_description": "Design voice assistants that answer routine calls, qualify callers, and route requests to the right person.",
        "full_description": "Plan and integrate conversational voice systems with clear caller disclosure, guarded actions, call summaries, and human escalation for complex requests.",
        "icon": "phone-call",
        "features": ["Call intent detection", "CRM-aware caller context", "Human transfer and fallback paths", "Call summaries with audit trails"],
        "deliverables": ["Conversation flow map", "Voice agent integration", "CRM and calendar hooks", "Test and handover guide"],
        "delivery_timeline": "3–6 weeks", "demo_type": "chatbot", "sort_order": 11,
    },
    {
        "slug": "crm-implementation-migration",
        "name": "CRM Implementation & Migration",
        "category": "AI & Automation",
        "short_description": "Configure a practical CRM pipeline and migrate records with validation, ownership rules, and team training.",
        "full_description": "Map the current sales process, clean and migrate agreed records, configure lifecycle stages and permissions, then verify reports and integrations with the team.",
        "icon": "users-round",
        "features": ["Pipeline and field design", "Deduplication and data mapping", "Role-aware access setup", "Workflow and report configuration"],
        "deliverables": ["CRM configuration", "Migration mapping sheet", "Validation and exception report", "Team operating guide"],
        "delivery_timeline": "2–5 weeks", "demo_type": "workflow", "sort_order": 12,
    },
    {
        "slug": "business-knowledge-rag-systems",
        "name": "AI Knowledge Base & RAG Search Systems",
        "category": "AI & Automation",
        "short_description": "Make approved business documents searchable through grounded AI answers with source citations and access controls.",
        "full_description": "Build a retrieval workflow around selected internal documents, with chunking and evaluation, permission-aware retrieval, citations, and a safe fallback when evidence is missing.",
        "icon": "book-open-check",
        "features": ["Document ingestion and indexing", "Permission-aware retrieval", "Source-linked responses", "Evaluation and no-answer handling"],
        "deliverables": ["RAG architecture and index", "Search or chat interface", "Evaluation question set", "Operations and refresh guide"],
        "delivery_timeline": "3–6 weeks", "demo_type": "chatbot", "sort_order": 13,
    },
    {
        "slug": "ecommerce-operations-automation",
        "name": "E-Commerce Operations Automation",
        "category": "Marketing & Growth",
        "short_description": "Connect store events to inventory, customer support, fulfillment, and reporting workflows.",
        "full_description": "Automate agreed Shopify or WooCommerce operations with idempotent event handling, consent-aware customer messages, exception queues, and traceable handoffs.",
        "icon": "shopping-bag",
        "features": ["Order and fulfillment event flows", "Inventory exception alerts", "Support and CRM synchronization", "Retry-safe webhook processing"],
        "deliverables": ["Store integration map", "Configured automation workflows", "Exception handling dashboard", "Runbook and test cases"],
        "delivery_timeline": "2–5 weeks", "demo_type": "workflow", "sort_order": 14,
    },
    {
        "slug": "ui-ux-conversion-optimization",
        "name": "UI/UX & Conversion Optimization",
        "category": "Engineering",
        "short_description": "Improve key journeys with accessible interface design, usability reviews, and measurable experiments.",
        "full_description": "Review priority journeys, identify friction from observed evidence, prototype improvements, and set up analytics events or controlled experiments to evaluate changes.",
        "icon": "panels-top-left",
        "features": ["Journey and usability review", "Accessible responsive prototypes", "Analytics event planning", "Experiment and learning backlog"],
        "deliverables": ["UX findings and priorities", "Design system recommendations", "Prototype screens", "Measurement plan"],
        "delivery_timeline": "2–4 weeks", "demo_type": "audit", "sort_order": 15,
    },
    {
        "slug": "email-deliverability-automation",
        "name": "Email Marketing & Deliverability Systems",
        "category": "Marketing & Growth",
        "short_description": "Set up consent-based email journeys, domain authentication, list hygiene, and delivery monitoring.",
        "full_description": "Create a maintainable email foundation with SPF, DKIM, and DMARC alignment, clear opt-in records, suppression handling, useful segmentation, and reviewed automation journeys.",
        "icon": "mail-check",
        "features": ["Sender authentication review", "Consent and suppression sync", "Lifecycle journey automation", "Delivery and bounce monitoring"],
        "deliverables": ["Email platform configuration", "Journey and segment map", "Authentication checklist", "Monitoring and governance guide"],
        "delivery_timeline": "2–4 weeks", "demo_type": "workflow", "sort_order": 16,
    },
    {
        "slug": "data-analytics-bi-dashboards",
        "name": "Data Analytics & BI Dashboards",
        "category": "Engineering",
        "short_description": "Turn operational data into trusted dashboards with clear definitions, refresh rules, and access controls.",
        "full_description": "Model selected business data, document metric definitions, validate source-to-dashboard totals, and deliver role-appropriate views with an agreed refresh cadence.",
        "icon": "chart-no-axes-combined",
        "features": ["Source and metric mapping", "Data quality checks", "Role-based dashboard views", "Refresh and failure monitoring"],
        "deliverables": ["Data model and definitions", "Interactive BI dashboards", "Validation notes", "Refresh and ownership runbook"],
        "delivery_timeline": "3–6 weeks", "demo_type": "audit", "sort_order": 17,
    },
    {
        "slug": "social-media-automation-scheduling",
        "name": "Social Media Automation & Scheduling",
        "category": "Marketing & Growth",
        "short_description": "Organize content planning, approval, scheduling, and reporting across supported social channels.",
        "full_description": "Connect a content calendar to review and publishing workflows, preserve channel-specific formatting, and keep human approval before posts are scheduled or sent.",
        "icon": "share-2",
        "features": ["Shared content calendar", "Approval and revision workflow", "Channel-aware scheduling", "Published-post reporting"],
        "deliverables": ["Editorial workflow setup", "Channel integrations", "Reusable content templates", "Reporting and access guide"],
        "delivery_timeline": "2–4 weeks", "demo_type": "content", "sort_order": 18,
    },
    {
        "slug": "cloud-devops-security-hardening",
        "name": "Cloud Deployment, DevOps & Security Hardening",
        "category": "Engineering",
        "short_description": "Prepare production deployments with repeatable releases, monitored services, backups, and security controls.",
        "full_description": "Assess the target environment and application, configure infrastructure and release automation, document secrets and recovery procedures, and prioritize concrete hardening actions.",
        "icon": "cloud-cog",
        "features": ["Repeatable deployment pipeline", "Secrets and access review", "Health checks and alerts", "Backup and recovery validation"],
        "deliverables": ["Deployment configuration", "Security findings and fixes", "Monitoring and backup setup", "Operations runbook"],
        "delivery_timeline": "2–5 weeks", "demo_type": "audit", "sort_order": 19,
    },
    {
        "slug": "api-integration-middleware-engineering",
        "name": "API Integration & Middleware Engineering",
        "category": "Engineering",
        "short_description": "Connect business applications through documented APIs, resilient middleware, and observable data flows.",
        "full_description": "Design secure integrations with explicit data contracts, authentication boundaries, idempotency, retries, and actionable failure handling between your business systems.",
        "icon": "plug-zap",
        "features": ["API contract and auth design", "Resilient sync and retry logic", "Webhook verification", "Structured logs and alerts"],
        "deliverables": ["Integration architecture", "Middleware endpoints or workflows", "Contract and failure tests", "Support and monitoring guide"],
        "delivery_timeline": "2–5 weeks", "demo_type": "workflow", "sort_order": 20,
    },
]

PORTFOLIO_SEED = [
    {
        "slug": "omnichannel-lead-automation-blueprint",
        "title": "Omnichannel Lead Capture & CRM Blueprint",
        "category": "AI Automation",
        "summary": "Reference architecture uniting Next.js inquiry forms, deterministic lead scoring, HMAC-signed n8n webhooks, consent checks, and Kanban pipeline routing.",
        "tech_stack": ["Next.js", "FastAPI", "PostgreSQL", "n8n", "Gemini API"],
        "architecture_notes": "Includes duplicate email detection, referral tracking, CSV import/export, and approval-gated follow-up sequences.",
        "is_blueprint": True,
    },
    {
        "slug": "multilingual-whatsapp-booking-blueprint",
        "title": "Multilingual Booking & WhatsApp Assistant Blueprint",
        "category": "Chatbots & Scheduling",
        "summary": "Timezone-aware appointment scheduler (15/30/60 min) with break rules, holiday calendars, double-booking lock, and opt-in WhatsApp notifications.",
        "tech_stack": ["FastAPI", "pytz", "WhatsApp Cloud API", "Google Calendar API"],
        "architecture_notes": "Supports English, Hindi, and Gujarati inquiries with human handoff and instant unsubscribe handling.",
        "is_blueprint": True,
    },
    {
        "slug": "dual-currency-agency-portal-blueprint",
        "title": "Dual-Currency Client & Billing Portal Blueprint",
        "category": "Custom Software",
        "summary": "Three-role RBAC workspace (Admin, Client, Employee) with quotations approval workflow, manual INR/USD invoicing, and deliverables storage.",
        "tech_stack": ["Next.js", "TypeScript", "FastAPI", "Manual Invoicing", "Cloudinary"],
        "architecture_notes": "Super Admin records offline payment confirmations and every mark-paid action is written to the audit log.",
        "is_blueprint": True,
    },
]

CASE_STUDIES_SEED = [
    {
        "slug": "b2b-services-lead-pipeline-blueprint",
        "title": "Sample Blueprint: B2B Agency Lead-to-Proposal Automation",
        "industry": "B2B Services",
        "challenge": "Distributed leads arriving via website forms, WhatsApp, and spreadsheets cause delayed responses, duplicate records, and unapproved informal quotes.",
        "solution": "Centralized FastAPI + PostgreSQL CRM with automated lead scoring, 8-stage Kanban pipeline, AI draft quote generation gated by admin approval, and n8n follow-up reminders.",
        "stack_used": ["Next.js", "FastAPI", "PostgreSQL", "n8n", "Google Gemini API"],
        "expected_outcomes": [
            "Single source of truth for leads, duplicates, and referrals",
            "Approval-gated quotation lifecycle before client offers",
            "Automated meeting confirmations and consent-checked reminders",
        ],
        "is_blueprint": True,
    },
    {
        "slug": "d2c-multilingual-support-blueprint",
        "title": "Sample Blueprint: D2C Multilingual AI Support & Retention",
        "industry": "E-Commerce / D2C",
        "challenge": "Indian and international shoppers inquire across English, Hindi, and Gujarati outside standard business hours, overwhelming small support teams.",
        "solution": "24/7 Gemini-powered support widget and opt-in WhatsApp assistant backed by human ticket escalation, structured FAQ context, and unsubscribe preferences.",
        "stack_used": ["Google Gemini API", "WhatsApp Cloud API", "n8n", "FastAPI"],
        "expected_outcomes": [
            "24/7 multilingual triage across EN, HI, and GU",
            "Full conversation history with one-click clear/export",
            "Zero unsolicited bulk messaging via consent ledger checks",
        ],
        "is_blueprint": True,
    },
]

BLOG_SEED = [
    {
        "slug": "how-to-structure-secure-n8n-webhooks",
        "title": "How to Structure HMAC-Authenticated n8n Webhooks in Production",
        "excerpt": "A practical engineering guide to signing outbound and inbound n8n webhook payloads, enforcing idempotency, and respecting customer opt-in consent.",
        "content": (
            "## Why Unsigned Webhooks Are a Risk\n"
            "Exposing raw n8n webhook URLs without authentication allows anyone who discovers the endpoint to inject fake leads or trigger customer messages.\n\n"
            "## Adding HMAC-SHA256 Signatures\n"
            "Sign the raw JSON payload bytes using a shared `N8N_WEBHOOK_SECRET` and send the digest inside `X-AIVORYX-Signature: sha256=<hex>`. "
            "On the receiving side, verify with constant-time comparison (`hmac.compare_digest`).\n\n"
            "## Consent Before Dispatch\n"
            "Always check the recipient's consent ledger before invoking marketing email or WhatsApp workflows. If a user unsubscribed, record the execution as `skipped_no_consent` instead of sending."
        ),
        "category": "n8n Automation",
        "tags": ["n8n", "webhooks", "security", "hmac"],
        "read_time_minutes": 6,
        "seo_title": "HMAC-Authenticated n8n Webhooks Guide | AIVORYX AI STUDIO",
        "seo_description": "Learn how to secure n8n webhooks with HMAC-SHA256 signatures, retry queues, and customer consent gating.",
    },
    {
        "slug": "approval-gated-ai-quote-generation",
        "title": "Why AI-Generated Quotes Should Always Require Human Approval",
        "excerpt": "Designing safe commercial AI workflows where Gemini produces structured draft estimates that leadership reviews before sending binding offers.",
        "content": (
            "## The Guardrail Principle\n"
            "Large language models excel at structuring scope checklists and clarifying assumptions, but they should never commit your company to binding commercial offers without review.\n\n"
            "## Recommended Status Lifecycle\n"
            "Store every Gemini output with `is_ai_estimated=True` and `status='draft_estimate'`. Only a `super_admin` action can promote the record to `final_offer`, logged in the audit trail.\n\n"
            "## Pairing Deterministic Formulas with AI\n"
            "Combine transparent math (such as ROI calculators and rule-based lead scoring) with optional AI narrative analysis so stakeholders can always verify the underlying numbers."
        ),
        "category": "AI Engineering",
        "tags": ["gemini", "ai-agents", "governance", "quotations"],
        "read_time_minutes": 5,
        "seo_title": "Approval-Gated AI Quotes | AIVORYX AI STUDIO",
        "seo_description": "Implement safe human-in-the-loop approval flows for AI-generated project estimates and proposals.",
    },
    {
        "slug": "manual-dual-currency-invoicing",
        "title": "Architecting Manual Dual-Currency Invoicing",
        "excerpt": "Serve Indian and international clients with clear INR/USD invoices and auditable offline payment records.",
        "content": (
            "## Keep Billing Records Traceable\n"
            "Record bank transfers, UPI, cash, or cheque confirmations as manual payment records and keep the invoice reference and operator in the audit trail.\n\n"
            "## Dual-Currency Support\n"
            "Store currency explicitly (`INR` or `USD`) on quotations, invoices, and payment records so financial analytics never mix currencies erroneously."
        ),
        "category": "Engineering",
        "tags": ["invoicing", "offline-payments", "audit", "saas"],
        "read_time_minutes": 5,
        "seo_title": "Manual Dual-Currency Invoicing | AIVORYX",
        "seo_description": "Best practices for auditable INR/USD manual invoicing in FastAPI and Next.js.",
    },
    {
        "slug": "multilingual-ai-support-en-hi-gu",
        "title": "Building Multilingual AI Support in English, Hindi, and Gujarati",
        "excerpt": "A practical workflow for language-aware support that preserves meaning, privacy, and a clear path to a human agent.",
        "content": "## Detect Language Carefully\nUse the customer's chosen language when available and treat automatic detection as a hint. Short greetings and mixed-language messages can be ambiguous.\n\n## Keep Knowledge Consistent\nMaintain reviewed source answers for each language or a translation workflow with human review for policy and safety text. Preserve product names and identifiers.\n\n## Route With Context\nWhen escalating, pass the conversation, detected language, and unresolved question to the support queue so customers do not need to repeat themselves.\n\n## Test Realistic Messages\nBuild a small evaluation set with code switching, spelling variation, and unsupported questions. Check correctness and escalation behavior, not just fluent wording.\n\n## Protect Customer Data\nLimit what is sent to model providers, set retention rules, and avoid including secrets or unrelated records in prompts.",
        "category": "AI Engineering", "tags": ["multilingual", "support", "gemini", "human-handoff"], "read_time_minutes": 6,
        "seo_title": "Multilingual AI Support: English, Hindi and Gujarati", "seo_description": "Plan multilingual AI support with reviewed knowledge, human handoff, privacy controls, and practical language testing.",
    },
    {
        "slug": "lead-qualification-followups-without-spam",
        "title": "Automating Lead Qualification and Follow-Ups Without Spamming",
        "excerpt": "Use useful qualification signals, consent checks, and stop conditions to make lead automation respectful and reliable.",
        "content": "## Ask for Only Useful Details\nCollect the information needed to route an inquiry, such as service interest and preferred contact method. Make optional fields clear.\n\n## Score Transparently\nUse a small, explainable set of signals and show staff why a lead received a score. Treat the score as a prioritization aid, not a decision about a person.\n\n## Check Consent at Send Time\nStore the source and timestamp of opt-in and check the current consent record immediately before each marketing message. Suppress opted-out contacts.\n\n## Add Rate Limits and Stop Rules\nLimit follow-up frequency, stop when a person replies or books, and send failures to a review queue instead of retrying indefinitely.\n\n## Measure Operational Quality\nReview delivery failures, duplicate records, opt-outs, and response handling. Avoid optimizing only for message volume.",
        "category": "CRM & Automation", "tags": ["crm", "lead-qualification", "consent", "n8n"], "read_time_minutes": 6,
        "seo_title": "Respectful Automated Lead Qualification and Follow-Ups", "seo_description": "Build lead workflows with explainable scoring, consent checks, rate limits, and reliable stop conditions.",
    },
    {
        "slug": "practical-rag-business-knowledge-bases",
        "title": "Practical RAG Architecture for Business Knowledge Bases",
        "excerpt": "A grounded design for document retrieval that keeps permissions, source citations, and evaluation in the system from day one.",
        "content": "## Start With a Narrow Use Case\nChoose a repeatable question set and an authoritative document collection. Record who owns each source and how updates are approved.\n\n## Prepare Documents Deliberately\nExtract text with page and section metadata, remove duplicate boilerplate, and chunk around meaningful headings rather than using one fixed size for every file.\n\n## Retrieve Within Access Boundaries\nApply user permissions before returning passages. Retrieval filters should be enforced server-side and tested with users who have different access.\n\n## Ground and Cite Answers\nAsk the model to answer from retrieved evidence, cite document sections, and say when evidence is insufficient. Do not treat a fluent response as proof.\n\n## Evaluate and Refresh\nUse representative questions to check retrieval and answer quality. Track source versions and re-index after approved document changes.",
        "category": "AI Engineering", "tags": ["rag", "knowledge-base", "security", "evaluation"], "read_time_minutes": 7,
        "seo_title": "Practical RAG for Business Knowledge Bases", "seo_description": "Design business RAG systems with document preparation, access controls, citations, evaluation, and refresh workflows.",
    },
    {
        "slug": "nextjs-core-web-vitals-technical-seo-checklist",
        "title": "Core Web Vitals and Technical SEO Checklist for Next.js Sites",
        "excerpt": "A release checklist for metadata, rendering, images, interaction, accessibility, and crawlable routes in Next.js.",
        "content": "## Make Routes Discoverable\nUse stable URLs, descriptive titles and descriptions, canonical URLs where needed, and a sitemap containing only public pages intended for indexing.\n\n## Control Layout and Images\nReserve image dimensions, serve responsive formats, and keep the largest above-the-fold asset appropriately sized. Avoid layout shifts caused by late-loading content.\n\n## Keep Client JavaScript Focused\nUse server rendering for content that does not need browser state and load interactive components only where they add value.\n\n## Check Semantics and Accessibility\nUse one clear page heading, descriptive link text, keyboard-accessible controls, and labels for form fields. Search engines and people both benefit from clear structure.\n\n## Verify Production Behavior\nInspect generated metadata, robots rules, redirects, structured data, and real-user performance after deployment. Lab checks help find regressions but do not replace field data.",
        "category": "SEO & Web Engineering", "tags": ["nextjs", "technical-seo", "core-web-vitals", "accessibility"], "read_time_minutes": 7,
        "seo_title": "Next.js Core Web Vitals and Technical SEO Checklist", "seo_description": "Review crawlability, metadata, rendering, images, accessibility, and production performance for Next.js sites.",
    },
    {
        "slug": "preventing-double-bookings-timezone-schedulers",
        "title": "Preventing Double-Bookings in International Timezone Schedulers",
        "excerpt": "Model availability as UTC intervals, preserve local timezone intent, and protect booking writes against race conditions.",
        "content": "## Store the User's Timezone\nAsk for or infer an IANA timezone such as Asia/Kolkata. Display local times clearly and include the timezone abbreviation in confirmations.\n\n## Compare Instants in UTC\nConvert proposed slots to UTC before overlap checks. Keep the original timezone for display and recurring availability rules.\n\n## Recheck During the Write\nTwo requests can select the same open slot concurrently. Revalidate availability inside a transaction and use a database constraint or lock strategy suitable for the database.\n\n## Include Real Availability Rules\nApply working hours, breaks, holidays, meeting duration, and buffers consistently. Define how daylight-saving transitions are handled for affected zones.\n\n## Confirm and Reconcile\nSend confirmations only after the booking commits. Use idempotency keys for provider callbacks and provide staff with a way to reconcile calendar sync failures.",
        "category": "Booking & Engineering", "tags": ["timezones", "booking", "postgresql", "reliability"], "read_time_minutes": 6,
        "seo_title": "Preventing Double-Bookings in Timezone-Aware Schedulers", "seo_description": "Build reliable international booking with UTC comparisons, transaction-time checks, timezone rules, and idempotent sync.",
    },
    {
        "slug": "human-in-the-loop-ai-approval-queues",
        "title": "Designing Human-in-the-Loop Approval Queues for AI Workflows",
        "excerpt": "Make AI review queues actionable with evidence, explicit states, safe retries, and a clear audit history.",
        "content": "## Define the Decision Boundary\nList which actions AI may prepare and which actions require a person. Sending an external offer or changing customer data may need approval even when a draft is automated.\n\n## Show Evidence With the Draft\nPresent source documents, extracted fields, confidence signals where meaningful, and validation errors beside the proposed action.\n\n## Model Explicit States\nUse clear states such as draft, pending review, approved, rejected, and expired. Record who acted, when, and what changed.\n\n## Make Retries Safe\nGive each requested action an idempotency key and separate generation retries from execution retries. A timeout must not create duplicate external actions.\n\n## Learn From Review Outcomes\nTrack common corrections and rejection reasons to improve prompts, validation, and source data. Keep human decisions in scope and avoid turning approval into a rubber stamp.",
        "category": "AI & Automation", "tags": ["human-in-the-loop", "ai-governance", "approvals", "audit"], "read_time_minutes": 6,
        "seo_title": "Human-in-the-Loop Approval Queues for AI Workflows", "seo_description": "Design safe AI approval queues with evidence, explicit states, idempotent actions, and useful audit trails.",
    },
    {
        "slug": "fastapi-postgresql-production-security-checklist",
        "title": "Security Checklist for FastAPI and PostgreSQL Production Apps",
        "excerpt": "A practical baseline for secrets, identity, database access, validation, backups, and operational visibility.",
        "content": "## Protect Configuration and Secrets\nKeep credentials out of source control, use environment-specific secret storage, rotate credentials after exposure, and avoid printing secret values in logs.\n\n## Enforce Identity and Permissions\nVerify tokens and issuer settings, apply role checks on every protected operation, and test both allowed and denied access paths.\n\n## Limit Database Exposure\nUse parameterized ORM queries, a least-privilege database role, encrypted connections where supported, and a network policy that restricts database access.\n\n## Validate Inputs and Bound Work\nSet request size limits, validate schemas, rate-limit sensitive endpoints, and use timeouts for external calls. Return errors without leaking internals.\n\n## Prepare for Recovery\nMonitor health and failures, encrypt backups, test restoration, and document the recovery owner and procedure. A backup that has never been restored is unverified.",
        "category": "Security", "tags": ["fastapi", "postgresql", "security", "operations"], "read_time_minutes": 7,
        "seo_title": "FastAPI and PostgreSQL Production Security Checklist", "seo_description": "Harden FastAPI and PostgreSQL deployments with secret handling, RBAC, database controls, validation, monitoring, and tested backups.",
    },
]

FAQ_SEED = [
    {"category": "General", "question": "Do you serve both Indian and international clients?", "answer": "Yes. Custom quotations, invoicing, and booking support both INR and USD, with international timezone conversion and English, Hindi, and Gujarati interfaces.", "sort_order": 1},
    {"category": "AI Features", "question": "Are AI-generated quotations final binding offers?", "answer": "No. Every AI-generated estimate is saved as a draft requiring Super Admin review and approval before becoming a final commercial offer.", "sort_order": 2},
    {"category": "Automation", "question": "How do you prevent unsolicited spam messages?", "answer": "All marketing workflows check our ConsentPreference ledger before dispatch. Users can manage opt-ins or unsubscribe anytime from the Unsubscribe page.", "sort_order": 3},
    {"category": "Security", "question": "How are API keys and sensitive customer fields protected?", "answer": "Secrets are stored solely in environment variables (never hardcoded). Passwords use bcrypt hashing, sensitive fields like tax IDs use Fernet encryption, and all key actions write to an audit log.", "sort_order": 4},
    {"category": "Payments", "question": "Which payment models are supported?", "answer": "One-time payments, advance payments, milestone billing, and monthly subscriptions with discount codes and auditable manual/offline payment records.", "sort_order": 5},
    {"category": "Meetings", "question": "How does double-booking prevention work?", "answer": "Before confirming or rescheduling any 15, 30, or 60-minute meeting, the backend checks overlapping UTC windows, employee shifts, break times, weekends, and holidays.", "sort_order": 6},
]

WORKFLOWS_SEED = [
    {"slug": "lead-collection", "name": "Automatic Lead Collection", "description": "Captures new web/demo/chatbot leads, logs CRM activity, and notifies sales.", "trigger_event": "lead.created", "webhook_path": "aivoryx-lead-created", "channel": "internal", "requires_approval": False, "respects_consent": False, "n8n_template_file": "01_lead_collection.json"},
    {"slug": "whatsapp-support", "name": "WhatsApp Customer Support", "description": "Routes opt-in WhatsApp inquiries to support/Gemini triage.", "trigger_event": "whatsapp.inbound", "webhook_path": "aivoryx-whatsapp-support", "channel": "whatsapp", "requires_approval": False, "respects_consent": True, "n8n_template_file": "02_whatsapp_support.json"},
    {"slug": "email-marketing", "name": "Consent-Based Email Marketing", "description": "Sends approved campaigns strictly to opted-in subscribers.", "trigger_event": "campaign.email_send", "webhook_path": "aivoryx-email-marketing", "channel": "email", "requires_approval": True, "respects_consent": True, "n8n_template_file": "03_email_marketing.json"},
    {"slug": "customer-followups", "name": "Customer Follow-Ups", "description": "Schedules polite follow-ups for active leads awaiting replies.", "trigger_event": "lead.followup_due", "webhook_path": "aivoryx-customer-followups", "channel": "email", "requires_approval": True, "respects_consent": True, "n8n_template_file": "04_customer_followups.json"},
    {"slug": "appointment-confirmation", "name": "Appointment Confirmation", "description": "Dispatches booking confirmation details and calendar invite metadata.", "trigger_event": "appointment.booked", "webhook_path": "aivoryx-appointment-confirmation", "channel": "internal", "requires_approval": False, "respects_consent": False, "n8n_template_file": "05_appointment_confirmation.json"},
    {"slug": "meeting-reminders", "name": "Meeting Reminders", "description": "Sends 24h and 1h pre-meeting reminders to attendees and hosts.", "trigger_event": "appointment.reminder", "webhook_path": "aivoryx-meeting-reminders", "channel": "internal", "requires_approval": False, "respects_consent": False, "n8n_template_file": "06_meeting_reminders.json"},
    {"slug": "invoice-reminders", "name": "Invoice Reminders", "description": "Alerts clients about upcoming or overdue invoice due dates.", "trigger_event": "invoice.reminder", "webhook_path": "aivoryx-invoice-reminders", "channel": "internal", "requires_approval": True, "respects_consent": False, "n8n_template_file": "07_invoice_reminders.json"},
    {"slug": "project-updates", "name": "Project Updates", "description": "Notifies clients when project milestones or deliverables are uploaded.", "trigger_event": "project.updated", "webhook_path": "aivoryx-project-updates", "channel": "internal", "requires_approval": False, "respects_consent": False, "n8n_template_file": "08_project_updates.json"},
    {"slug": "payment-notifications", "name": "Payment Notifications", "description": "Confirms manually recorded invoice payments and updates finance logs.", "trigger_event": "payment.verified", "webhook_path": "aivoryx-payment-notifications", "channel": "internal", "requires_approval": False, "respects_consent": False, "n8n_template_file": "09_payment_notifications.json"},
    {"slug": "customer-feedback", "name": "Customer Feedback", "description": "Requests post-delivery feedback from clients with feedback opt-in.", "trigger_event": "project.completed", "webhook_path": "aivoryx-customer-feedback", "channel": "feedback", "requires_approval": True, "respects_consent": True, "n8n_template_file": "10_customer_feedback.json"},
    {"slug": "social-content-prep", "name": "Social Media Content Preparation", "description": "Prepares drafted social posts for editorial approval before publishing.", "trigger_event": "content.social_prep", "webhook_path": "aivoryx-social-content-prep", "channel": "social", "requires_approval": True, "respects_consent": False, "n8n_template_file": "11_social_content_prep.json"},
    {"slug": "daily-business-reports", "name": "Daily Business Reports", "description": "Compiles daily leads, bookings, open tickets, and verified payments summary.", "trigger_event": "report.daily_summary", "webhook_path": "aivoryx-daily-business-reports", "channel": "reporting", "requires_approval": False, "respects_consent": False, "n8n_template_file": "12_daily_business_reports.json"},
]


def seed_database(db: Session) -> None:
    """Idempotent seed for catalog data, workflow definitions, and optional env-configured Super Admin."""
    for item in SERVICES_SEED:
        if not db.query(Service).filter(Service.slug == item["slug"]).first():
            db.add(Service(**item))


    for port in PORTFOLIO_SEED:
        if not db.query(PortfolioItem).filter(PortfolioItem.slug == port["slug"]).first():
            db.add(PortfolioItem(**port))

    for cs in CASE_STUDIES_SEED:
        if not db.query(CaseStudy).filter(CaseStudy.slug == cs["slug"]).first():
            db.add(CaseStudy(**cs))

    for post in BLOG_SEED:
        if not db.query(BlogPost).filter(BlogPost.slug == post["slug"]).first():
            db.add(BlogPost(**post))

    if db.query(FAQ).count() == 0:
        for faq in FAQ_SEED:
            db.add(FAQ(**faq))

    for wf in WORKFLOWS_SEED:
        if not db.query(AutomationWorkflow).filter(AutomationWorkflow.slug == wf["slug"]).first():
            db.add(AutomationWorkflow(**wf))

    # Optional Super Admin bootstrap ONLY if explicitly provided via environment variables
    settings = get_settings()
    if settings.SEED_ADMIN_EMAIL and settings.SEED_ADMIN_PASSWORD:
        email = settings.SEED_ADMIN_EMAIL.lower().strip()
        if not db.query(User).filter(User.email == email).first():
            db.add(
                User(
                    email=email,
                    full_name=settings.SEED_ADMIN_NAME,
                    hashed_password=hash_password(settings.SEED_ADMIN_PASSWORD),
                    role="super_admin",
                    is_active=True,
                    is_email_verified=True,
                )
            )
    db.commit()
