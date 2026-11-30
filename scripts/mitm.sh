#!/usr/bin/env bash
# Capture duo-root traffic with mitmproxy and write a HAR on exit, then sanitize it.
# Usage: scripts/mitm.sh <capture-name>   (then: scripts/emulator.sh proxy on ... proxy off)
set -euo pipefail
cd "$(dirname "$0")/.."
name="${1:?capture name, e.g. p4-settings-toggle}"
dir="workspace/traffic"; mkdir -p "$dir"
raw="$dir/$name.raw.har"
echo "proxy on 0.0.0.0:8080 -> $raw  (ctrl-c to stop and sanitize)"
trap 'echo; uv run nrea sanitize-har "$raw" "$dir/$name.sanitized.har"; echo "use the .sanitized.har for analysis/agents"' EXIT
mitmdump --listen-port 8080 --set hardump="$raw" --set block_global=false \
  --allow-hosts '(^|\.)duolingo\.com$|(^|\.)duolingo\.cn$|(^|\.)duolingo-cdn\.com$|googleapis\.com$'
