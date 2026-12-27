#!/usr/bin/env bash
# Download a full backup of the hosted (Supabase) database to backend/backups/. The free plan's own backups aren't
# something to rely on, and after launch Supabase holds forecasts and grades your Mac doesn't.
#
#   cd backend && scripts/deploy/backup_supabase.sh
#
# Restore into a scratch local database to check one (never over the real one without thinking):
#   docker compose exec -T db createdb -U polypicker restorecheck
#   docker compose exec -T db pg_restore -U polypicker -d restorecheck --no-owner < backups/<file>.dump
#
# Uses pg_dump from the local Postgres container, so nothing else to install. Asks for the Supabase owner
# session-pooler URL (hidden) unless REMOTE_DATABASE_URL is set. Keeps the newest 8 backups.
set -euo pipefail
cd "$(dirname "$0")/../.."

docker compose ps --status running db >/dev/null 2>&1 || { echo "Local Postgres isn't running: open -a Docker && docker compose up -d"; exit 1; }
if [ -z "${REMOTE_DATABASE_URL:-}" ]; then
  read -rsp "Supabase session-pooler URL (postgres owner, hidden): " REMOTE_DATABASE_URL; echo
fi

mkdir -p backups
OUT="backups/supabase-$(date +%Y%m%d-%H%M).dump"
# Only Supabase's own schema is dumped (public), not its auth/storage internals.
docker compose exec -T -e PGURL="$REMOTE_DATABASE_URL" db sh -c 'pg_dump "$PGURL" -Fc --no-owner --no-privileges --schema=public' > "$OUT"
[ -s "$OUT" ] || { rm -f "$OUT"; echo "Backup failed (empty file)"; exit 1; }
echo "Saved $OUT ($(du -h "$OUT" | cut -f1))"

ls -1t backups/supabase-*.dump | tail -n +9 | xargs -r rm -f
