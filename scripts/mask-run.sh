#!/usr/bin/env bash
# A copy of a device run that is safe to hand to an agent and to quote from: the hooks' events as
# the scrubbed timeline, the app's part of each dump with its notification records in full, and the
# device's log, all with the test user's id and the device id replaced.
# Usage: scripts/mask-run.sh <run_dir>     -> <run_dir>/masked/
# The run's own files (frida-events.jsonl, logcat-full.txt, payloads/, the dumps) hold the ids and
# stay where they are, in workspace/.
set -euo pipefail
cd "$(dirname "$0")/.."
run="${1:?run_dir}"; out="$run/masked"
mkdir -p "$out/dumps"
mask() { sed -E 's/[0-9]{15}/<uid>/g; s/[0-9a-f]{64}/<device-id>/g'; }
if [ -f "$run/frida-events.jsonl" ]; then
  scripts/harvest-events.py "$run/frida-events.jsonl" --payload --jobs >"$out/timeline.txt"
fi
if [ -f "$run/deliveries.tsv" ]; then cp "$run/deliveries.tsv" "$out/deliveries.tsv"; fi
if [ -f "$run/logcat-full.txt" ]; then mask <"$run/logcat-full.txt" >"$out/logcat.txt"; fi
for d in "$run"/[0-9][0-9]*-*/; do
  [ -f "$d/notif.txt" ] || continue
  name="$(basename "$d")"
  { scripts/clock-run.sh summary "$d" 2>/dev/null || true
    echo "-- the app's notification records, in full"
    awk '/^  [A-Za-z]/{f = 0} /NotificationRecord\(/{f = index($0, "pkg=com.duolingo ") > 0} f' "$d/notif.txt"
  } | mask >"$out/dumps/$name.txt"
  if [ -f "$d/screen.png" ]; then cp "$d/screen.png" "$out/dumps/$name.png"; fi
done
echo "masked copy in $out: $(find "$out/dumps" -name '*.txt' | wc -l | tr -d ' ') dumps"
