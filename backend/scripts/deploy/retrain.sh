#!/usr/bin/env bash
# Weekly retrain on the Mac, then ship only the new models to Supabase.
#
#   cd backend && scripts/deploy/retrain.sh            # all sports
#   cd backend && scripts/deploy/retrain.sh nba soccer # some of them
#
# Why on the Mac: training needs the training-only tables (lineup possessions, FPL, NGS...) that are never uploaded,
# and it takes longer than a free host allows. The hosted jobs never train, so the local `models` table stays the
# source of truth and `polypicker push-models` can copy just the new models across (same ids), leaving Supabase's
# newer forecasts and grades untouched. The next hosted `refresh`/`run-all` forecasts with them.
#
# Needs: Docker running (local Postgres), and the Supabase *owner* session-pooler URL, asked for (hidden) unless
# REMOTE_DATABASE_URL is already set in your shell. Never put it in a file in this repo.
set -euo pipefail
cd "$(dirname "$0")/../.."
PP=.venv/bin/polypicker

docker compose ps --status running db >/dev/null 2>&1 || { echo "Local Postgres isn't running: open -a Docker && docker compose up -d"; exit 1; }
SPORTS=("$@"); [ ${#SPORTS[@]} -eq 0 ] && SPORTS=(nba nfl soccer)

echo "1/4 Catching up local data from the public sources (results the models learn from)…"
$PP run-all --quick

echo "2/4 Training: ${SPORTS[*]}"
for s in "${SPORTS[@]}"; do
  case "$s" in
    nba) $PP train ;;
    nfl) $PP nfl train ;;
    soccer)
      for lg in $(.venv/bin/python -c "from polypicker.soccer.leagues import LEAGUES; print(' '.join(LEAGUES))"); do
        echo "   soccer $lg"; $PP soccer train -l "$lg"
      done ;;
    *) echo "Unknown sport '$s' (nba, nfl, soccer)"; exit 1 ;;
  esac
done

if [ -z "${REMOTE_DATABASE_URL:-}" ]; then
  read -rsp "Supabase session-pooler URL (postgres owner, hidden): " REMOTE_DATABASE_URL; echo
fi
export REMOTE_DATABASE_URL

echo "3/4 What would change on Supabase:"
$PP push-models --dry-run
read -rp "Push these models to Supabase? [y/N] " ok
[ "$ok" = "y" ] || [ "$ok" = "Y" ] || { echo "Not pushed. Run '$PP push-models' later to ship them."; exit 0; }

echo "4/4 Pushing…"
$PP push-models
echo "Done. Supabase forecasts with the new models from its next refresh/run-all (or run the 'refresh' job by hand in GitHub Actions)."
