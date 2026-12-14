#!/usr/bin/env bash
# The detached watch for real web pushes (Q-084): the project's own Chrome profiles online and
# headless through the hours at which the server may send, each with a watcher of its own, and
# one heartbeat. It belongs to no session: `status` is the first step of every session while it
# runs. The current run's folder is kept in workspace/web/webpush-rig-current.
#
#   scripts/webpush-rig.sh start <run-dir> <profile-dir>:<port> [<profile-dir>:<port> ...]
#       Each profile must already hold the site as allowed (the held start of
#       docs/03-environment.md comes first). The rig reads the profile's own file and refuses
#       one that does not: a push that arrives without the permission is dropped and the
#       subscription deleted. The site is NREA_PUSH_SITE (default www.duolingo.com).
#   scripts/webpush-rig.sh status
#   scripts/webpush-rig.sh stop      asks each browser to quit; never in its first minutes online
#
# The heartbeat writes one line a minute: the clock, the power source, the lid and whether each
# browser answers; every tenth minute also the state of each browser's push connection. A gap
# between two lines is a time the Mac slept or the rig was down: `status` lists the gaps, and a
# push with a short lifetime cannot be ruled out for a gap. On battery the Mac sleeps after a
# minute without use, so the rig holds it awake: always on AC power, and on battery until
# NREA_RIG_HOLD_UNTIL (HH:MM, local time on the day of the start, default 23:45) while the
# battery is at NREA_RIG_BATTERY_FLOOR percent or more (default 40). A closed lid on battery
# still pauses everything.
#
# A watcher ends when its browser closes the connection, which Chrome does when the Mac dozes.
# The heartbeat starts it again within a minute while the browser answers, and writes a line
# "watcher restarted" into the run's rig.log; `status` lists those lines. Chrome reads its
# stored log of push events back to the new watcher, so a push is not lost; what a service
# worker requested between the end and the restart is.
#
# Read what a browser received only with scripts/webpush-events.py <run-dir>/<name>/raw.jsonl.
set -euo pipefail
cd "$(dirname "$0")/.."
node="${REA_NODE:-$(command -v node || echo "$HOME/.local/share/rea/node/bin/node")}"
pointer="workspace/web/webpush-rig-current"
last="workspace/web/webpush-rig-last"
site="${NREA_PUSH_SITE:-www.duolingo.com}"

alive() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }
answers() { curl -fsS -m 3 "http://127.0.0.1:$1/json/version" >/dev/null 2>&1; }
stamp() { date '+%Y-%m-%d %H:%M:%S %Z'; }

# Does the profile's own file hold the site's notifications as allowed (setting 1)?
allowed() {
  python3 - "$1" "$site" <<'PY'
import json
import sys

prefs = json.load(open(sys.argv[1] + "/Default/Preferences"))
found = prefs.get("profile", {}).get("content_settings", {}).get("exceptions", {}).get("notifications", {})
sys.exit(0 if any(sys.argv[2] in k and v.get("setting") == 1 for k, v in found.items()) else 1)
PY
}

# Counts only, from a watcher's private file. Chrome replays its stored log to a new watcher,
# so the events logged since this watcher attached are counted apart.
counts() {
  python3 - "$1" <<'PY'
import json
import sys
from datetime import datetime

start = None
total = new = requests = 0
for line in open(sys.argv[1]):
    try:
        item = json.loads(line)
    except ValueError:
        continue
    kind = item.get("kind")
    if kind == "watch-start" and start is None:
        start = datetime.fromisoformat(item["ts"].replace("Z", "+00:00")).timestamp()
    elif kind == "background-event":
        total += 1
        if start is not None and float(item.get("event", {}).get("timestamp", 0)) >= start - 5:
            new += 1
    elif kind == "request":
        requests += 1
print(f"events in Chrome's log: {total}, logged since this start: {new}; requests by a worker: {requests}")
PY
}

# Start a profile's watcher, detached, and keep its pid.
watch() {
  local run="$1" name="$2" port="$3"
  nohup "$node" scripts/webpush-watch.mjs watch "$port" "$run/$name" >>"$run/$name/watch.out" 2>&1 </dev/null &
  echo $! >"$run/pids/watch-$port.pid"
  disown
}

heartbeat() {
  local run="$1" n=0 hold_until floor
  hold_until="$(cat "$run/hold-until")"; floor="$(cat "$run/battery-floor")"
  while :; do
    local now_s at batt power pct lid browsers="" hold=none
    now_s="$(date +%s)"; at="$(stamp)"
    batt="$(pmset -g batt 2>/dev/null || true)"
    case "$batt" in *"AC Power"*) power=AC ;; *"Battery Power"*) power=battery ;; *) power=unknown ;; esac
    pct="$(printf '%s' "$batt" | grep -o '[0-9]*%' | head -1 || true)"
    if ioreg -r -k AppleClamshellState -d 4 2>/dev/null | grep -q '"AppleClamshellState" = Yes'; then
      lid=closed
    else
      lid=open
    fi
    while IFS=$'\t' read -r name port _ <&3; do
      if ! answers "$port"; then
        browsers="$browsers $name=DOWN"
      elif alive "$run/pids/watch-$port.pid"; then
        browsers="$browsers $name=up"
      else
        watch "$run" "$name" "$port"
        echo "$at watcher restarted: $name on port $port" >>"$run/rig.log"
        browsers="$browsers $name=up,watcher-restarted"
      fi
    done 3<"$run/rig.tsv"
    # Each hold lasts a little over a minute and is renewed by the next line.
    if [ "$power" = AC ]; then
      hold=ac; caffeinate -s -t 75 >/dev/null 2>&1 </dev/null &
    elif [ "$now_s" -lt "$hold_until" ] && [ "${pct%\%}" -ge "$floor" ] 2>/dev/null; then
      hold=battery; caffeinate -i -t 75 >/dev/null 2>&1 </dev/null &
    fi
    echo "$now_s $at power=$power $pct lid=$lid hold=$hold$browsers"
    if [ $((n % 10)) -eq 0 ]; then
      while IFS=$'\t' read -r name port _ <&3; do
        echo "$now_s $at gcm $name: $("$node" scripts/webpush-watch.mjs gcm "$port" 2>&1 </dev/null | tail -1 | cut -c1-300)"
      done 3<"$run/rig.tsv"
    fi
    n=$((n + 1))
    sleep 60
  done
}

case "${1:-}" in
  start)
    run="${2:?run dir}"; shift 2
    [ "$#" -ge 1 ] || { echo "give at least one <profile-dir>:<port>" >&2; exit 2; }
    if [ -f "$pointer" ] && alive "$(cat "$pointer")/pids/heartbeat.pid"; then
      echo "already running in $(cat "$pointer"): stop it first" >&2; exit 1
    fi
    for spec in "$@"; do
      profile="${spec%:*}"
      [ -f "$profile/Default/Preferences" ] || { echo "no profile at $profile" >&2; exit 1; }
      allowed "$profile" || { echo "REFUSED: $(basename "$profile") does not hold $site as allowed. Do the held start first." >&2; exit 1; }
    done
    mkdir -p "$run/pids"
    : >"$run/rig.tsv"
    # The hold's end as an epoch: that hour today, already past if the start comes after it.
    date -j -f '%Y-%m-%d %H:%M' "$(date +%F) ${NREA_RIG_HOLD_UNTIL:-23:45}" +%s >"$run/hold-until"
    echo "${NREA_RIG_BATTERY_FLOOR:-40}" >"$run/battery-floor"
    echo "$run" >"$pointer"
    for spec in "$@"; do
      profile="${spec%:*}"; port="${spec##*:}"; name="$(basename "$profile")"
      mkdir -p "$run/$name"
      # The watcher first: it waits for the browser and is attached before the push connection is up.
      watch "$run" "$name" "$port"
      if scripts/webpush-chrome.sh start "$profile" "$port" headless 2>&1 | tee -a "$run/rig.log"; then
        printf '%s\t%s\t%s\n' "$name" "$port" "$profile" >>"$run/rig.tsv"
        echo "$(stamp) online: $name on port $port" | tee -a "$run/rig.log"
      else
        kill "$(cat "$run/pids/watch-$port.pid")" 2>/dev/null || true
        echo "$(stamp) NOT STARTED: $name on port $port" | tee -a "$run/rig.log" >&2
      fi
    done
    [ -s "$run/rig.tsv" ] || { echo "no browser started" >&2; exit 1; }
    nohup "$0" _heartbeat "$run" >>"$run/heartbeat.log" 2>&1 </dev/null &
    echo $! >"$run/pids/heartbeat.pid"
    disown
    echo "$(stamp) heartbeat started; on battery it holds the Mac awake until $(date -r "$(cat "$run/hold-until")" '+%H:%M') while at $(cat "$run/battery-floor")% or more" | tee -a "$run/rig.log"
    ;;
  _heartbeat)
    heartbeat "${2:?run dir}"
    ;;
  status)
    if [ -f "$pointer" ]; then
      run="$(cat "$pointer")"
    elif [ -f "$last" ]; then
      run="$(cat "$last")"; echo "no web-push watch is running; the last one, stopped:"
    else
      echo "no web-push watch has been started"; exit 0
    fi
    echo "run: $run   now: $(stamp)"
    while IFS=$'\t' read -r name port _ <&3; do
      if answers "$port"; then b="answers on port $port"; else b="NOT RUNNING"; fi
      if alive "$run/pids/watch-$port.pid"; then w=running; else w="NOT RUNNING"; fi
      raw="$run/$name/raw.jsonl"; counted="nothing recorded"; last=never
      if [ -f "$raw" ]; then
        counted="$(counts "$raw")"
        last="$(date -r "$raw" '+%Y-%m-%d %H:%M:%S')"
      fi
      echo "  $name: browser $b; watcher $w; $counted; file last written $last"
    done 3<"$run/rig.tsv"
    hb="$run/heartbeat.log"
    if alive "$run/pids/heartbeat.pid"; then echo "  heartbeat: running"; else echo "  heartbeat: NOT RUNNING"; fi
    if [ -f "$hb" ]; then
      echo "    first: $(grep ' power=' "$hb" | head -1 | cut -d' ' -f2-)"
      echo "    last:  $(grep ' power=' "$hb" | tail -1 | cut -d' ' -f2-)"
      grep ' power=' "$hb" | awk '
        prev && $1 - prev > 150 { printf "    GAP: no line from %s to %s (%d min): asleep or down\n", was, $2 " " $3 " " $4, ($1 - prev) / 60; gaps++ }
        { prev = $1; was = $2 " " $3 " " $4 }
        END { if (!gaps) print "    no gap between its lines" }'
      while IFS=$'\t' read -r name _ <&3; do
        echo "    $(grep " gcm $name: " "$hb" | tail -1 | cut -d' ' -f2- || true)"
      done 3<"$run/rig.tsv"
    fi
    if grep -q 'watcher restarted' "$run/rig.log" 2>/dev/null; then
      echo "  watchers restarted by the heartbeat (a worker's requests just before each are not recorded):"
      grep 'watcher restarted' "$run/rig.log" | sed 's/^/    /'
    fi
    echo "  power: $(pmset -g batt | head -1)"
    ;;
  stop)
    [ -f "$pointer" ] || { echo "no web-push watch has been started"; exit 0; }
    run="$(cat "$pointer")"
    if alive "$run/pids/heartbeat.pid"; then
      hb_pid="$(cat "$run/pids/heartbeat.pid")"
      # Its caffeinate hold and its sleep outlive it otherwise (up to 75 s awake after the stop):
      # list them first, as they belong to init once the heartbeat is gone.
      hb_kids="$(pgrep -P "$hb_pid" || true)"
      kill "$hb_pid" 2>/dev/null || true
      [ -z "$hb_kids" ] || kill $hb_kids 2>/dev/null || true
    fi
    while IFS=$'\t' read -r name port _ <&3; do
      if answers "$port"; then scripts/webpush-chrome.sh stop "$port" 2>&1 | tee -a "$run/rig.log" || true; fi
      sleep 1
      if alive "$run/pids/watch-$port.pid"; then kill "$(cat "$run/pids/watch-$port.pid")" 2>/dev/null || true; fi
      echo "$(stamp) stopped: $name on port $port" | tee -a "$run/rig.log"
    done 3<"$run/rig.tsv"
    # No watch is running now: `nrea status` stops naming one, and `status` here shows the last.
    mv "$pointer" "$last"
    ;;
  *)
    sed -n '2,24p' "$0"; exit 2 ;;
esac
