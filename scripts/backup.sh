#!/usr/bin/env bash
# Creates a verified backup: <dir>/asalari_<utc time>.dump (+ .sha256) and, with Docker, uploads archive.
#
#   scripts/backup.sh [dir]                      Docker Compose installation
#   DATABASE_URL=... scripts/backup.sh [dir]     any PostgreSQL (pg_dump on PATH)
#
# KEEP_DAYS (default 30): older backups made by this script are removed. 0 keeps everything.
set -euo pipefail
cd "$(dirname "$0")/.."
DIR="${1:-backups}"
KEEP_DAYS="${KEEP_DAYS:-30}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FILE="$DIR/asalari_$STAMP.dump"
mkdir -p "$DIR"
trap 'rm -f "$FILE.part"' EXIT

if [[ -n "${DATABASE_URL:-}" ]]; then
  pg_dump --format=custom --no-owner --dbname="$DATABASE_URL" > "$FILE.part"
  pg_restore --list "$FILE.part" > /dev/null
else
  docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" --format=custom --no-owner "$POSTGRES_DB"' > "$FILE.part"
  docker compose exec -T db pg_restore --list < "$FILE.part" > /dev/null
  docker compose exec -T api tar -C /data -czf - uploads > "$DIR/asalari_${STAMP}_uploads.tgz"
fi
mv "$FILE.part" "$FILE"
(cd "$DIR" && sha256sum "$(basename "$FILE")" > "$(basename "$FILE").sha256")
if [[ "$KEEP_DAYS" -gt 0 ]]; then
  find "$DIR" -maxdepth 1 -name 'asalari_*' -type f -mtime "+$KEEP_DAYS" -delete
fi
echo "Backup: $FILE ($(wc -c < "$FILE") bytes)"
