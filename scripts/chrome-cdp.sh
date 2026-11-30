#!/usr/bin/env bash
# Start Chrome with a dedicated, persistent profile and CDP on 127.0.0.1:9222 for rea's browser tools.
# Chrome 136+ ignores --remote-debugging-port on the default profile, hence the dedicated one.
# The profile holds Duolingo session cookies, so it lives OUTSIDE the repo.
set -euo pipefail
profile="${NREA_CHROME_PROFILE:-$HOME/.notification-rea/chrome-profile}"
mkdir -p "$profile"
port="${1:-9222}"
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --remote-debugging-port="$port" --remote-debugging-address=127.0.0.1 \
  --user-data-dir="$profile" --no-first-run "https://www.duolingo.com" >/dev/null 2>&1 &
sleep 2
curl -fsS "http://127.0.0.1:$port/json/version" | head -c 300; echo
echo "CDP endpoint: http://127.0.0.1:$port  (Eli: log in to Duolingo in this window once)"
