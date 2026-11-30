#!/usr/bin/env bash
# Poll `dumpsys notification --noredact` (plus Duolingo alarms/jobs every 10th poll) into
# workspace/notif-dumps/. Parse later with:
#   uv run nrea notif-log workspace/notif-dumps/<serial>/*.txt --out workspace/notif-events.jsonl
# Usage: scripts/notif-poller.sh <serial> [interval_seconds=120]
# Keeps the Mac awake while running (caffeinate) - but lid-closed on battery still sleeps.
set -euo pipefail
cd "$(dirname "$0")/.."
serial="${1:?serial, e.g. emulator-5554}"; interval="${2:-120}"
out="workspace/notif-dumps/$serial"; mkdir -p "$out"
echo "polling $serial every ${interval}s -> $out (ctrl-c to stop)"
i=0
caffeinate -i -w $$ &
while true; do
  ts="$(date -u +%Y%m%dT%H%M%SZ)"
  adb -s "$serial" shell dumpsys notification --noredact >"$out/$ts.txt" 2>/dev/null || echo "$ts: adb failed"
  if (( i % 10 == 0 )); then
    adb -s "$serial" shell dumpsys alarm 2>/dev/null | grep -i -B2 -A6 duolingo >"$out/$ts.alarm.txt" || true
    adb -s "$serial" shell dumpsys jobscheduler 2>/dev/null | grep -i -B2 -A12 duolingo >"$out/$ts.jobs.txt" || true
  fi
  i=$((i+1)); sleep "$interval"
done
