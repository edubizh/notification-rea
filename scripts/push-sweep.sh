#!/usr/bin/env bash
# One sweep of our own push payloads on duo-root, offline (ADR 0005, Q-046): load a snapshot, check
# the offline rule, attach the observe-only hooks, and hand the app every kind of a spec file with
# `scripts/clock-run.sh deliver-all` (which checks offline again before each delivery).
# Usage: scripts/push-sweep.sh <snapshot> <run_dir> <spec file> [settle_seconds=12]
# The snapshot must hold a live Duolingo process. A process started by the delivery itself never
# finishes the handler's state load without a network, so nothing is shown and every later delivery
# waits behind it (seen 2026-12-09). The script refuses a snapshot without one (exit 6).
# The device's log holds the test user's id: read <run_dir>/logcat-masked.txt, never logcat-full.txt.
# Afterwards load the live install's snapshot again before any network (docs/03-environment.md).
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
snap="${1:?snapshot}"; run="${2:?run_dir}"; spec="${3:?spec file}"; settle="${4:-12}"
serial="${CLOCK_RUN_SERIAL:-emulator-5554}"
mkdir -p "$run"
adb -s "$serial" emu avd snapshot load "$snap" >/dev/null
sleep 6
for _ in 1 2 3 4 5 6; do scripts/clock-run.sh guard >/dev/null 2>&1 && break; sleep 3; done
scripts/clock-run.sh guard  # exits 3 on a device that may be online
adb -s "$serial" shell 'su 0 kill $(pidof frida-server) 2>/dev/null; su 0 /data/local/tmp/frida-server -D'
sleep 2
pid="$(adb -s "$serial" shell pidof com.duolingo | tr -d '\r')"
[ -n "$pid" ] || { echo "REFUSED: no live Duolingo process in $snap; a cold one shows nothing offline." >&2; exit 6; }
"$(uv tool dir)/frida-tools/bin/python" scripts/frida/observe-spawn.py com.duolingo "$run/frida-events.jsonl" \
  >"$run/hooks.out" 2>&1 &
hooks=$!
adb -s "$serial" logcat -v threadtime -b main,system,events,crash -T 1 >"$run/logcat-full.txt" 2>&1 &
logcat=$!
finish() {
  kill "$hooks" "$logcat" 2>/dev/null || true
  sed -E 's/[0-9]{15}/<uid>/g; s/[0-9a-f]{64}/<device-id>/g' "$run/logcat-full.txt" >"$run/logcat-masked.txt" || true
}
trap finish EXIT
sleep 5
CLOCK_RUN_SHOW=brief scripts/clock-run.sh dump "$run" baseline
scripts/clock-run.sh deliver-all "$run" "$spec" "$settle"
echo "the app's process at the end: $(adb -s "$serial" shell pidof com.duolingo | tr -d '\r') (it was $pid)"
