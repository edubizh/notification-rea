#!/usr/bin/env bash
# Wait for the first notification a package posts on an online emulator, and record around it.
# It only reads the device: `dumpsys notification` once a minute, and a filtered logcat into
# <out_dir>/logcat-filtered.txt (the app's own lines, FCM delivery, notification events).
# Usage: scripts/harvest-watch.sh <serial> <out_dir> [deadline_hours=12] [package=com.duolingo]
# Exit codes:
#   0  a notification was posted (its dump is <out_dir>/posted-<time>.dumpsys.txt)
#   2  the deadline passed with nothing posted
#   3  the Mac's battery fell below HARVEST_MIN_BATTERY (default 25) on battery power, and the
#      emulator was powered off cleanly so the install survives
#   4  adb lost the device
#   5  the disk that holds the emulator fell below HARVEST_MIN_DISK_MB (default 400) free, and the
#      emulator was powered off cleanly (a full disk would corrupt the install)
# With HARVEST_KEEP_GOING=1 it does not end at a notification: it saves a dump and notes a line each
# time the package's posted notifications change (posted, replaced, gone), and keeps its guards up.
# Use it once the first push has been read; scripts/harvest-rig.sh sets it by default.
# <out_dir>/watch.log keeps one line per event: start, clock skew, host sleep gaps, the end.
# Keeps the Mac awake while running (caffeinate) - but lid-closed on battery still sleeps.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
serial="${1:?serial, e.g. emulator-5554}"; out="${2:?output directory under workspace/}"
hours="${3:-12}"; pkg="${4:-com.duolingo}"
interval=60; min_batt="${HARVEST_MIN_BATTERY:-25}"
min_disk="${HARVEST_MIN_DISK_MB:-400}"; avd_home="${ANDROID_AVD_HOME:-$HOME/.android/avd}"
mkdir -p "$out"
log="$out/logcat-filtered.txt"; notes="$out/watch.log"
note() { echo "$(date '+%F %T %Z') $*" | tee -a "$notes"; }

keep="${HARVEST_KEEP_GOING:-0}"; from_now=""; [ "$keep" = 1 ] && from_now=1
record() {  # the filtered logcat; restarted by the loop if adb drops it. Keep-going mode starts it
  # at the present line, so that a restarted watcher does not append the phone's whole buffer again.
  adb -s "$serial" logcat -v threadtime -b main,system,events,crash ${from_now:+-T} ${from_now:+1} 2>/dev/null |
    grep --line-buffered -i -E "${pkg##*.}|c2dm|FirebaseMessaging|notification_(enqueue|cancel|clicked)" >>"$log" &
  recorder=$!
}
trap 'kill $(jobs -p) 2>/dev/null' EXIT
caffeinate -i -w $$ &
record
start=$(date +%s); last=$start; fails=0; skew_noted=""; last_sig="unread"
note "start: $pkg on $serial, deadline ${hours}h, battery guard ${min_batt}%$([ "$keep" = 1 ] && echo ', keeps going after a notification')"

while true; do
  now=$(date +%s)
  (( now - last > 3 * interval )) && note "gap: the Mac did not run this loop for $((now - last)) s (asleep?)"
  last=$now
  kill -0 "$recorder" 2>/dev/null || { note "logcat recorder restarted"; record; }

  if dump="$(adb -s "$serial" shell dumpsys notification --noredact 2>/dev/null)" && [ -n "$dump" ]; then
    fails=0
    dev="$(adb -s "$serial" shell date +%s 2>/dev/null | tr -d '\r')"
    if [[ "$dev" =~ ^[0-9]+$ ]]; then
      skew=$((dev - $(date +%s)))
      if (( skew > 5 || skew < -5 )) && [ "$skew_noted" != "$((skew / 60))" ]; then
        note "clock: the device is ${skew} s from the Mac"; skew_noted="$((skew / 60))"
      fi
    fi
    if [ "$keep" = 1 ]; then  # after the first push: log every change and keep guarding
      now_sig="$(grep -A60 "NotificationRecord.*pkg=$pkg" <<<"$dump" | grep -E '^ *(key|when)=' |
        tr -d ' ' | paste -sd' ' -)"
      if [ "$now_sig" != "$last_sig" ]; then
        ts="$(date +%Y%m%d-%H%M%S)"
        echo "$dump" >"$out/posted-$ts.dumpsys.txt"
        adb -s "$serial" shell dumpsys alarm 2>/dev/null >"$out/posted-$ts.alarm.txt"
        note "changed: the notifications of $pkg are now: ${now_sig:-none} -> $out/posted-$ts.dumpsys.txt"
        last_sig="$now_sig"
      fi
    elif grep -q "NotificationRecord.*pkg=$pkg" <<<"$dump" ||
       grep -q "notification_enqueue: .*,$pkg," "$log" 2>/dev/null; then
      ts="$(date +%Y%m%d-%H%M%S)"
      echo "$dump" >"$out/posted-$ts.dumpsys.txt"
      adb -s "$serial" shell dumpsys alarm 2>/dev/null >"$out/posted-$ts.alarm.txt"
      adb -s "$serial" shell dumpsys jobscheduler 2>/dev/null >"$out/posted-$ts.jobs.txt"
      note "posted: a $pkg notification is up -> $out/posted-$ts.dumpsys.txt"
      exit 0
    fi
  else
    fails=$((fails + 1))
    (( fails >= 5 )) && { note "end: adb lost $serial"; exit 4; }
  fi

  batt="$(pmset -g batt 2>/dev/null)"
  pct="$(grep -o '[0-9]*%' <<<"$batt" | head -1 | tr -d '%')"
  if grep -q "Battery Power" <<<"$batt" && [[ "$pct" =~ ^[0-9]+$ ]] && (( pct < min_batt )); then
    note "end: battery at ${pct}% on battery power; powering the emulator off cleanly"
    adb -s "$serial" shell reboot -p >/dev/null 2>&1
    for _ in $(seq 30); do adb -s "$serial" get-state >/dev/null 2>&1 || break; sleep 2; done
    exit 3
  fi

  free="$(df -m "$avd_home" 2>/dev/null | awk 'NR==2{print $4}')"
  if [[ "$free" =~ ^[0-9]+$ ]] && (( free < min_disk )); then
    note "end: ${free} MB free on the emulator's disk, under ${min_disk}; powering the emulator off cleanly"
    adb -s "$serial" shell reboot -p >/dev/null 2>&1
    for _ in $(seq 30); do adb -s "$serial" get-state >/dev/null 2>&1 || break; sleep 2; done
    exit 5
  fi

  (( now - start > hours * 3600 )) && { note "end: deadline of ${hours}h passed, nothing posted"; exit 2; }
  sleep "$interval"
done
