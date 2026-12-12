#!/bin/sh
# Render free plan has no pre-deploy step: migrate and seed on every start (both are idempotent).
set -e
alembic upgrade head
python -m app.cli seed
# First start only: ADMIN_PASSWORD (set in the Render dashboard) creates the "admin" account.
if [ -n "$ADMIN_PASSWORD" ]; then
  python -m app.cli create-admin admin --full-name "Bosh administrator" || true
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "$PORT" --workers 1 --no-server-header \
  --proxy-headers --forwarded-allow-ips='*'
