#!/usr/bin/env bash
# Restores a backup into an EMPTY database. It never overwrites existing tables.
#
#   scripts/restore.sh backups/asalari_X.dump                  Docker Compose installation
#   DATABASE_URL=... scripts/restore.sh backups/asalari_X.dump any PostgreSQL (pg_restore on PATH)
#
# See docs/BACKUP.md for replacing a live database.
set -euo pipefail
FILE="$(realpath "${1:?backup file}")"
cd "$(dirname "$0")/.."
if [[ -f "$FILE.sha256" ]]; then
  (cd "$(dirname "$FILE")" && sha256sum --check --quiet "$(basename "$FILE").sha256")
fi
COUNT_SQL="select count(*) from pg_tables where schemaname = 'public'"
if [[ -n "${DATABASE_URL:-}" ]]; then
  query() { psql --no-psqlrc -At --dbname="$DATABASE_URL" -c "$1"; }
  load() { pg_restore --no-owner --exit-on-error --single-transaction --dbname="$DATABASE_URL" "$FILE"; }
else
  query() { docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -c "$0"' "$1"; }
  load() {
    docker compose exec -T db sh -c \
      'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --exit-on-error --single-transaction' < "$FILE"
  }
fi
TABLES="$(query "$COUNT_SQL" | tr -d '\r')"
if [[ "$TABLES" != "0" ]]; then
  echo "Refusing: the target database already has $TABLES tables" >&2
  exit 1
fi
load
echo "Restored: $(query 'select count(*) from hives' | tr -d '') hives, $(query 'select count(*) from payments' | tr -d '') payments"
') hives, $(query 'select count(*) from payments' | tr -d '
') payments"
