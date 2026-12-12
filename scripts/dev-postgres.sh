#!/usr/bin/env bash
# Starts/stops the portable PostgreSQL used for local development without Docker (Git Bash, Windows).
# Usage: scripts/dev-postgres.sh start|stop|status
# PostgreSQL home: ASALARI_PG_HOME, else ~/.asalari, else the one SportZal Pro installed (~/.sportzal).
set -euo pipefail
if [ -n "${ASALARI_PG_HOME:-}" ]; then PG_HOME="$ASALARI_PG_HOME"
elif [ -d "$HOME/.asalari/pg17" ]; then PG_HOME="$HOME/.asalari"
else PG_HOME="$HOME/.sportzal"; fi
exec "$PG_HOME/pg17/pgsql/bin/pg_ctl.exe" -D "$(cygpath -m "$PG_HOME/pgdata")" \
  -l "$(cygpath -m "$PG_HOME/pg.log")" -o "-p 5440 -c listen_addresses=127.0.0.1" -w "${1:-status}"
