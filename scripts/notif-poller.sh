#!/usr/bin/env bash
# Poll `dumpsys notification --noredact` into workspace/notif-dumps/<serial>/, and the package's
# alarms and jobs every 10th poll into workspace/notif-dumps/<serial>/sched/.
# Parse later with:
#   uv run nrea notif-log workspace/notif-dumps/<serial>/*.txt --out workspace/notif-events.jsonl
# Usage: scripts/notif-poller.sh <serial> [interval_seconds=120] [package=com.duolingo]
# File names carry the Mac's local time. A failed or empty dump leaves no file behind.
# Keeps the Mac awake while running (caffeinate) - but lid-closed on battery still sleeps.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
serial="${1:?serial, e.g. emulator-5554}"; interval="${2:-120}"; pkg="${3:-com.duolingo}"
out="workspace/notif-dumps/$serial"; mkdir -p "$out/sched"
echo "polling $serial every ${interval}s for $pkg -> $out (ctrl-c to stop)"
i=0
caffeinate -i -w $$ &
while true; do
  ts="$(date +%Y%m%d-%H%M%S)"
  part="$out/$ts.txt.part"
  if adb -s "$serial" shell dumpsys notification --noredact >"$part" 2>/dev/null && [ -s "$part" ]; then
    mv "$part" "$out/$ts.txt"
  else
    rm -f "$part"; echo "$ts: adb failed, no dump written"
  fi
  if (( i % 10 == 0 )); then
    for what in alarm jobscheduler; do
      sched="$out/sched/$ts.$what.txt"
      adb -s "$serial" shell dumpsys "$what" 2>/dev/null | grep -B2 -A12 "$pkg" >"$sched" || rm -f "$sched"
    done
  fi
  i=$((i+1)); sleep "$interval"
done
