# AIVORYX AI STUDIO — API Reference Summary

Base prefix: `/api/v1` · Interactive Swagger UI: `/docs` · ReDoc: `/redoc`

## Core Router Groups
- **Public (`/public`)**: `/overview`, `/services`, `/services/{slug}`, `/portfolio`, `/case-studies`, `/blog`, `/blog/{slug}`, `/faqs`, `/content`, `POST /contact`, `POST /consent/unsubscribe`, `/integrations/status`
- **Auth (`/auth`)**: `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `GET /me`, `PUT /profile`, `POST /verify-email`, `POST /forgot-password`, `POST /reset-password`, `GET /google/login`, `GET /google/callback`
- **Super Admin (`/admin`)**: `/analytics`, `/users`, `/services`, `/projects`, `/tasks`, `/quotations`, `POST /quotations/{id}/approve`, `/campaigns`, `/blog`, `/holidays`, `/daily-reports`, `/tickets`, `/audit-logs`, `PUT /content/{key}`
- **Client (`/client`)**: `/overview`, `/projects/{id}/details`, `POST /quotations/request`, `POST /tickets`, `POST /tickets/{id}/reply`, `POST /messages`, `POST /documents`, `GET /payments`
- **Employee (`/employee`)**: `/overview`, `PATCH /tasks/{id}`, `POST /daily-reports`, `POST /time-logs`, `PUT /availability`, `POST /deliverables`
- **AI Studio (`/ai`)**: `/status`, `POST /chat`, `GET /history`, `DELETE /history/{id}`, `DELETE /history`, `POST /quote-generator`, `POST /website-audit`, `POST /content-generator`, `POST /lead-scoring`, `POST /roi-calculator`
- **CRM (`/crm`)**: `/stages`, `/leads`, `PATCH /leads/{id}`, `DELETE /leads/{id}`, `/leads/{id}/communications`, `/analytics`, `/referrals`, `POST /leads/import-csv`, `GET /leads/export-csv`
- **Automation (`/automation`)**: `/center`, `PATCH /workflows/{id}`, `POST /workflows/{id}/trigger`, `POST /executions/{id}/retry`, `POST /executions/{id}/approve`, `POST /webhooks/n8n-callback`
- **Booking (`/booking`)**: `/info`, `/slots`, `POST /appointments`, `GET /appointments`, `PATCH /appointments/{id}/reschedule`, `POST /appointments/{id}/cancel`
- **Payments (`/payments`)**: `POST /discounts`, `POST /invoices`, `GET /invoices`, `PATCH /invoices/{invoice_id}/mark-paid`, `GET /history`
