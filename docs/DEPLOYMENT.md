# Production Deployment Guide (Vercel + Railway + PostgreSQL + n8n)

## 1. Local Docker Launch
```bash
cp .env.example .env
# Populate POSTGRES_PASSWORD, JWT_SECRET_KEY, ENCRYPTION_KEY, N8N_BASIC_AUTH_PASSWORD, SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD
docker compose up --build
```
Services:
- Frontend: `http://localhost:3000`
- Backend API + Swagger Docs: `http://localhost:8000/docs`
- n8n Workflow Engine: `http://localhost:5678`
- PostgreSQL 16: `localhost:5432`

## 2. Backend & PostgreSQL on Railway
1. Create a new Railway project and add **PostgreSQL 16**.
2. Deploy the `/backend` folder using `backend/Dockerfile`.
3. Configure environment variables from `.env.example` (`APP_ENV=production`, `DATABASE_URL`, `JWT_SECRET_KEY`, `ENCRYPTION_KEY`, `CORS_ORIGINS`, plus external provider keys).
4. Set healthcheck path to `/health`.
5. Run database migrations:
   ```bash
   alembic revision --autogenerate -m "initial schema"
   alembic upgrade head
   ```

## 3. Frontend on Vercel
1. Import the repository into Vercel and set **Root Directory** to `frontend`.
2. Add environment variables:
   - `NEXT_PUBLIC_API_URL=https://<your-railway-domain>/api/v1`
   - `NEXT_PUBLIC_SITE_URL=https://<your-domain>`
   - Optional: `NEXT_PUBLIC_GA_MEASUREMENT_ID`, `NEXT_PUBLIC_WHATSAPP_NUMBER`
3. Connect custom domain and verify HTTPS (automatic via Vercel & Railway).

## 4. n8n Automation Setup
1. Deploy n8n on Railway or Docker using the official `n8nio/n8n` image.
2. Import all 12 JSON workflow files from `n8n/workflows/`.
3. Set `N8N_WEBHOOK_SECRET` and `BACKEND_URL` identically in both Backend and n8n.

## 5. Backups & Monitoring
- Schedule `scripts/backup_db.sh` via cron (daily) and store encrypted dumps off-server (S3/R2/GCS).
- Monitor `/health` and `/api/v1/health` with Uptime Kuma / Better Stack.
- Set `SENTRY_DSN` for error alerting.
