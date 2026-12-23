#!/usr/bin/env bash
set -euo pipefail

# Automated PostgreSQL backup with retention cleanup for AIVORYX AI STUDIO
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/aivoryx_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "ERROR: DATABASE_URL is not set." >&2
  exit 1
fi

echo "Starting PostgreSQL backup -> ${OUT_FILE}"
pg_dump "${DATABASE_URL/+psycopg/}" | gzip > "${OUT_FILE}"
find "${BACKUP_DIR}" -name "aivoryx_*.sql.gz" -type f -mtime "+${RETENTION_DAYS}" -delete
echo "Backup complete. Retention: ${RETENTION_DAYS} days."
