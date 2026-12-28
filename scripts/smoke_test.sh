#!/usr/bin/env bash
# After each deploy: is the live site actually working end to end (Vercel → Render → Supabase)?
#
#   scripts/smoke_test.sh https://polypicker.vercel.app
#   scripts/smoke_test.sh https://polypicker.vercel.app https://polypicker-api.onrender.com   # also hit Render directly
#
# The first request may take ~1 minute if Render was asleep; the script waits for it.
set -uo pipefail
WEB="${1:?usage: scripts/smoke_test.sh <web-url> [api-url]}"; WEB="${WEB%/}"
API="${2:-}"; API="${API%/}"
fail=0

check() {  # check <label> <url> <expected-status> [text that must appear]
  local body code
  body=$(curl -sS -L -m 120 -w '\n%{http_code}' "$2" 2>&1); code="${body##*$'\n'}"; body="${body%$'\n'*}"
  if [ "$code" != "$3" ]; then echo "FAIL $1: HTTP $code ($2)"; fail=1; return; fi
  if [ -n "${4:-}" ] && ! grep -q "$4" <<<"$body"; then echo "FAIL $1: '$4' not in response ($2)"; fail=1; return; fi
  echo "ok   $1"
}

echo "Waking the API (can take a minute)…"
check "API health via the site"   "$WEB/api/v1/health"            200 '"database":"ok"'
[ -n "$API" ] && check "API health on Render" "$API/api/v1/health" 200 '"database":"ok"'
check "Home page"                 "$WEB/"                          200 'PolyPicker'
check "Spanish home page"         "$WEB/es"                        200 'PolyPicker'
check "NBA page"                  "$WEB/nba"                       200
check "NFL page"                  "$WEB/nfl"                       200
check "Soccer page"               "$WEB/soccer"                    200
check "NBA accuracy"              "$WEB/nba/accuracy"              200
check "NBA games data"            "$WEB/api/v1/games?limit=1"      200 '"data"'
check "Soccer games data"         "$WEB/api/v1/soccer/epl/games"   200 '"data"'
check "Old My bets link redirects" "$WEB/bets"                     200 'PolyPicker'
check "Unknown page is a 404"     "$WEB/this-page-does-not-exist"  404

# Security headers on the site.
# Headers of the final page (after any redirect), i.e. what a browser actually gets; GET, not HEAD.
hdrs=$(curl -sS -L -m 60 -D - -o /dev/null "$WEB/" | tr -d '\r' | awk '/^HTTP\//{block=""} {block=block $0 "\n"} END{printf "%s", block}')
hs="x-content-type-options"; [[ "$WEB" == https://* ]] && hs="strict-transport-security $hs"   # Vercel adds HSTS on https
for h in $hs; do
  grep -qi "^$h:" <<<"$hdrs" && echo "ok   header $h" || { echo "FAIL header $h missing. The site answered with:"; sed 's/^/       /' <<<"$hdrs"; fail=1; }
done

echo
if [ $fail -eq 0 ]; then echo "SMOKE TEST OK"; else echo "SMOKE TEST FAILED"; exit 1; fi
