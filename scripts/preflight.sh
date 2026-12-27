#!/usr/bin/env bash
# Run before every push to GitHub (Render and Vercel deploy from main automatically).
#
#   scripts/preflight.sh          # everything (~2-3 min)
#   SKIP_BUILD=1 scripts/preflight.sh
#
# Checks: no secrets or env files tracked, backend tests, web lint + types + production build.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0
step() { printf '\n== %s\n' "$1"; }
bad()  { printf "FAIL: %b\n" "$1"; fail=1; }

step "Secrets"
tracked_env=$(git ls-files -co --exclude-standard | grep -E '(^|/)\.env($|\.)' | grep -vE '\.env\.example$' || true)
[ -z "$tracked_env" ] || bad "env files would be committed: $tracked_env"
# Connection strings with a password, or API keys pasted into tracked/new files.
leaks=$(git ls-files -co --exclude-standard -z | xargs -0 grep -InE \
  'postgres(ql)?(\+psycopg)?://[^:@/ ]+:[^@/ <$*{]{6,}@[^ ]*supabase|sk-[A-Za-z0-9]{20,}|apiKey=[A-Za-z0-9]{16,}' 2>/dev/null \
  | grep -vE '^(docs/|.*\.md:|scripts/preflight\.sh)' || true)
[ -z "$leaks" ] && echo "ok" || bad "possible secrets:\n$leaks"

step "Backend tests"
out=$(cd backend && .venv/bin/python -m pytest -q 2>&1); rc=$?; echo "$out" | tail -1
[ $rc -eq 0 ] || bad "pytest (run: cd backend && .venv/bin/python -m pytest)"

step "Web lint"
(cd web && npx eslint . >/dev/null 2>&1 && echo ok) || bad "eslint (run: cd web && npx eslint .)"

step "Web types"
(cd web && npx tsc --noEmit >/dev/null 2>&1 && echo ok) || bad "tsc (run: cd web && npx tsc --noEmit; if it names .next/dev, delete web/.next/dev)"

if [ -z "${SKIP_BUILD:-}" ]; then
  step "Web production build"
  # Replaces web/.next: restart a running `npm run start` afterwards to serve the new build.
  (cd web && npm run build >/dev/null 2>&1 && echo ok) || bad "next build (run: cd web && npm run build)"
fi

echo
if [ $fail -eq 0 ]; then echo "PREFLIGHT OK: safe to push"; else echo "PREFLIGHT FAILED: fix the items above before pushing"; exit 1; fi
