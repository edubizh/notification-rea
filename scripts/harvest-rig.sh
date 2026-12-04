#!/usr/bin/env bash
# Run the harvest rig detached from the terminal session, so it outlives a /clear, a new session
# or a closed terminal. It starts the same three observe-only tasks as docs/03-environment.md:
# the Frida observe hooks, the notification poller, the watcher with its battery and disk guards,
# and a recorder of the phone's whole logcat.
# Usage:
#   scripts/harvest-rig.sh start <out_dir under workspace/> [deadline_hours=36] [serial=emulator-5554]
#   scripts/harvest-rig.sh status     # processes, last writes, pushes seen, clock skew, power
#   scripts/harvest-rig.sh stop       # stops the tasks; the emulator stays up
# The emulator and frida-server must already be up. The current run's folder is kept in
# workspace/harvest-current, so `status` and `stop` need no argument.
# The Mac still sleeps with the lid closed unless Eli has set `sudo pmset -a disablesleep 1`.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
pointer="workspace/harvest-current"
names=(hooks poller watcher logcat)

alive() { [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null; }
mtime() { [ -e "$1" ] && stat -f '%Sm' -t '%F %T' "$1" || echo "missing"; }
count() { local n; n="$(grep -c "$1" "$2" 2>/dev/null)"; echo "${n:-0}"; }

case "${1:-status}" in
  start)
    out="${2:?output directory under workspace/}"; hours="${3:-36}"; serial="${4:-emulator-5554}"
    if [ -f "$pointer" ]; then
      for n in "${names[@]}"; do
        alive "$(cat "$pointer")/pids/$n.pid" && { echo "already running: $n in $(cat "$pointer")"; exit 1; }
      done
    fi
    adb -s "$serial" get-state >/dev/null 2>&1 || { echo "no device $serial"; exit 1; }
    mkdir -p "$out/pids" "$out/watch"
    echo "$serial" >"$out/serial"
    nohup "$(uv tool dir)/frida-tools/bin/python" scripts/frida/observe-spawn.py com.duolingo \
      "$out/frida-events.jsonl" >"$out/hooks.out" 2>&1 &
    echo $! >"$out/pids/hooks.pid"
    nohup scripts/notif-poller.sh "$serial" 300 >"$out/poller.out" 2>&1 &
    echo $! >"$out/pids/poller.pid"
    # The first push was read on 2026-12-03, so the watcher now logs every change and goes on
    # (HARVEST_KEEP_GOING=0 brings back the stop at the first notification).
    HARVEST_KEEP_GOING="${HARVEST_KEEP_GOING:-1}" nohup scripts/harvest-watch.sh "$serial" "$out/watch" "$hours" \
      >"$out/watcher.out" 2>&1 &
    echo $! >"$out/pids/watcher.pid"
    # The whole logcat, not the watcher's filtered one: the watcher ends at the first notification,
    # and what explains a surprise (a zone change, a lost connection) is rarely in the filter.
    nohup adb -s "$serial" logcat -v threadtime -b main,system,events,crash >"$out/logcat-full.txt" 2>&1 &
    echo $! >"$out/pids/logcat.pid"
    echo "$out" >"$pointer"
    sleep 5
    exec "$0" status;;
  status)
    [ -f "$pointer" ] || { echo "no run recorded in $pointer"; exit 1; }
    out="$(cat "$pointer")"; serial="$(cat "$out/serial" 2>/dev/null || echo emulator-5554)"
    echo "run: $out   now: $(date '+%F %T %Z')"
    down=0
    for n in "${names[@]}"; do
      if alive "$out/pids/$n.pid"; then echo "  $n: running (pid $(cat "$out/pids/$n.pid"))"
      else echo "  $n: NOT RUNNING"; down=1; fi
    done
    ev="$out/frida-events.jsonl"
    echo "  hooks file: last write $(mtime "$ev"), pushes $(count '"hook": "fcm' "$ev")," \
      "posted $(count '"hook": "notify"' "$ev"), channels $(count '"hook": "channel"' "$ev")," \
      "processes hooked $(count '"hook": "ready"' "$ev")"
    echo "  watch log: last write $(mtime "$out/watch/watch.log")"
    tail -n 4 "$out/watch/watch.log" 2>/dev/null | sed 's/^/    /'
    if dev="$(adb -s "$serial" shell date +%s 2>/dev/null | tr -d '\r')" && [ -n "$dev" ]; then
      echo "  device clock: $((dev - $(date +%s))) s from the Mac"
      # The app passes the phone's zone on to the server, which then counts the user's days in it.
      zone="$(adb -s "$serial" shell getprop persist.sys.timezone 2>/dev/null | tr -d '\r')"
      want="${EMU_TZ:-$(readlink /etc/localtime | sed 's#.*/zoneinfo/##')}"
      if [ "$zone" = "$want" ]; then echo "  device zone: as set (the Mac's, or EMU_TZ)"
      else echo "  device zone: $zone, NOT $want"; down=1; fi
    else echo "  device: NOT REACHABLE over adb"; down=1; fi
    echo "  power: $(pmset -g batt | sed -n '1p;2p' | tr -s '\t ' ' ' | cut -c1-110 | tr '\n' ' ')"
    sd="$(pmset -g | awk '/SleepDisabled/ {print $2}')"
    echo "  lid-closed sleep disabled: $([ "${sd:-0}" = 1 ] && echo yes || echo "no (a closed lid pauses the rig)")"
    exit "$down";;
  stop)
    [ -f "$pointer" ] || { echo "no run recorded"; exit 0; }
    out="$(cat "$pointer")"
    for n in "${names[@]}"; do
      if alive "$out/pids/$n.pid"; then
        pid="$(cat "$out/pids/$n.pid")"; pkill -P "$pid" 2>/dev/null; kill "$pid" 2>/dev/null
        echo "stopped $n ($pid)"
      fi
    done;;
  *) echo "usage: $0 start <out_dir> [hours] [serial] | status | stop"; exit 1;;
esac
