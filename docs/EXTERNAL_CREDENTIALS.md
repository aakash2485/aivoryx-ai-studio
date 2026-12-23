# External Credentials & Approvals Required

AIVORYX AI STUDIO implements real SDK/REST/webhook integrations with zero fabricated mock responses. Supply the following environment variables in `.env` (backend) and `frontend/.env.local` (frontend) to activate each third-party service:

| Integration | Required Env Variables | Where to Obtain | Status Without Key |
|-------------|------------------------|-----------------|--------------------|
| **PostgreSQL** | `DATABASE_URL` | Railway Postgres / Docker / Supabase | Falls back to local SQLite dev DB (`aivoryx_dev.db`) |
| **Security Secrets** | `JWT_SECRET_KEY`, `ENCRYPTION_KEY` | Generate locally via Python `secrets` & `Fernet.generate_key()` | Required in `APP_ENV=production` |
| **Initial Super Admin** | `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD` | Choose your admin credentials | No default admin account created |
| **Google Gemini API** | `GEMINI_API_KEY`, `GEMINI_MODEL` | Google AI Studio | AI endpoints honestly return `configured: false` (ROI & deterministic Lead Score still work) |
| **Google OAuth & Calendar/Meet** | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google Cloud Console (OAuth Consent + Calendar API) | Email/password login & DB booking work; Google SSO/Meet show `unconfigured` |
| **SMTP Email** | `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` | Resend / Brevo / Zoho / Google Workspace SMTP | Tokens created in DB; emails logged as unsent |
| **Cloudinary** | `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Cloudinary Console | Falls back to validated local `./uploads` directory |
| **n8n Automation** | `N8N_BASE_URL`, `N8N_WEBHOOK_SECRET` | Self-hosted n8n container (`docker-compose.yml`) | Executions recorded as `unconfigured` |
| **WhatsApp Business** | `WHATSAPP_BUSINESS_NUMBER`, `WHATSAPP_CLOUD_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID` | Meta Business Manager (requires template approval) | Floating button routes to `/contact` fallback |
| **Google Analytics** | `NEXT_PUBLIC_GA_MEASUREMENT_ID` | GA4 Property | Script omitted when unset |

## Manual / Offline Billing

Online payment gateway credentials are not required. Super Admin users create invoices and record bank transfer, UPI, cash, cheque, or other manual payments with references and notes via `PATCH /api/v1/payments/invoices/{invoice_id}/mark-paid`. The mark-paid action is protected by Super Admin RBAC and recorded in the audit log.
