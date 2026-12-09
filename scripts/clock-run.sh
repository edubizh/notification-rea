#!/usr/bin/env bash
# Offline clock run on duo-root (Q-042 pilot, Q-050 full run; protocol: findings/longitudinal/README.md, Part 1).
# The clock is moved only on a device shown to be offline first: airplane mode on, the packet block in
# place (everything the device sends is dropped, except loopback and adb), a ping that fails, and
# automatic time off. `step` and `runjob` check all four and refuse otherwise (exit 3).
# Usage:
#   scripts/clock-run.sh guard                    # adds the packet block, turns automatic time off, then checks
#   scripts/clock-run.sh dump <run_dir> <label>      # `summary <dump folder>` prints an earlier one again
#   scripts/clock-run.sh step <run_dir> <label> '<YYYY-MM-DD HH:MM:SS>' [settle_seconds=20]
#   scripts/clock-run.sh runjob <run_dir> <label> <job_id> [settle_seconds=15]
#   scripts/clock-run.sh next <run_dir> [settle_seconds=20]      # one hop, to the stop the app's own schedule names
#   scripts/clock-run.sh until <run_dir> '<YYYY-MM-DD HH:MM:SS>' [max_hops=12] [settle_seconds=20]
#   scripts/clock-run.sh deliver <run_dir> <label> <payload or spec file> [kind] [variant] [settle_seconds=15]
#   scripts/clock-run.sh deliver-all <run_dir> <spec file> [settle_seconds=15]
# `deliver` hands the app one push payload that we wrote (ADR 0005, Q-046): a broadcast to the app's
# own Firebase receiver, sent as root on the device, after the same offline check; then a dump. The
# script it runs is kept in <run_dir>/payloads/, and <run_dir>/deliveries.tsv lists each delivery:
# dump folder, kind, variant, the device's clock, and the line of <run_dir>/frida-events.jsonl after
# which its events begin. `deliver-all` does that for every kind of a spec file and each variant, in
# the file's order. NREA_FCM_SENDER names the app's sender id (default: read from the unpacked
# resources); NREA_UID_FILE a file under workspace/ with the install's user id, for payloads that
# write @UID@.
# <run_dir> belongs under workspace/. Each dump is a folder <NN>-<label>/ holding the device's time,
# `dumpsys alarm`, `dumpsys jobscheduler`, `dumpsys notification --noredact`, `dumpsys package`,
# WorkManager's unfinished work and a screenshot, and prints the app's part of each. The target of
# `step` is local time in the device's zone, as the device itself reads it; a hop that is not
# forwards is refused (exit 4). Hop to just past one alarm, never across two: an alarm that fires
# late decides by the hour it fires at. An inexact alarm fires on the hop only when the hop passes
# the END of its window (origWhen plus window in the dump); inside the window Android holds it, as
# on a real phone, for up to the window's length of real time.
# `next` reads the app's alarms and waiting work and hops to the earliest stop: a second past the
# end of an alarm's window, or past a job's due time (`nrea clock-next`; housekeeping work is no
# stop). Exit 5 when nothing is ahead. `until` repeats that while the next stop lies before the given
# time and the limit of hops is not reached. Both print each dump in five lines (`nrea clock-brief`);
# `summary <dump folder>` prints all of one.
# `runjob` forces one job (`cmd jobscheduler run -f`); it shows what the job does, not when Android
# would have run it.
# CLOCK_RUN_ADB names another adb (the tests use a stub); CLOCK_RUN_SERIAL another device.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
PKG=com.duolingo
ADB="${CLOCK_RUN_ADB:-adb}"
serial="${CLOCK_RUN_SERIAL:-emulator-5554}"
dev() { "$ADB" -s "$serial" shell "$@" | tr -d '\r'; }

has_block='iptables -w -C OUTPUT ! -o lo -j DROP && ip6tables -w -C OUTPUT ! -o lo -j DROP'
add_block='iptables -w -C OUTPUT ! -o lo -j DROP 2>/dev/null || { iptables -w -I OUTPUT ! -o lo -j DROP
  iptables -w -I OUTPUT -p tcp --sport 5555 -j ACCEPT; }
  ip6tables -w -C OUTPUT ! -o lo -j DROP 2>/dev/null || ip6tables -w -I OUTPUT ! -o lo -j DROP'

offline_or_refuse() {
  local why=()
  [ "$(dev cmd connectivity airplane-mode 2>/dev/null)" = enabled ] || why+=("airplane mode is not on")
  dev "su 0 sh -c '$has_block'" >/dev/null 2>&1 || why+=("the packet block is missing (run: guard)")
  if dev ping -c 1 -W 2 8.8.8.8 >/dev/null 2>&1; then why+=("a ping got through"); fi
  [ "$(dev settings get global auto_time 2>/dev/null)" = 0 ] || why+=("automatic time is on (run: guard)")
  if (( ${#why[@]} )); then
    printf 'REFUSED: %s.\n' "${why[@]}" >&2
    echo "The clock is not moved, and no job is forced, on a device that may be online." >&2
    exit 3
  fi
}

summary() {  # <dump folder>: the app's alarms, jobs, notifications and enabled components
  local d="$1"
  echo "== $(basename "$d"): $(sed -n 2p "$d/when.txt")"
  echo "-- alarms"
  grep -A5 "Alarm{.* $PKG}" "$d/alarm.txt" | grep -v -e 'policyWhenElapsed' -e '^--$' | cut -c1-170 || echo "   (none)"
  echo "-- jobs"
  awk -v pkg="$PKG/" '/JOB #/{f = ($0 ~ /^  JOB #/) && index($0, pkg) > 0} /^[A-Za-z]/{f = 0}
    f && /^  JOB #|PERIODIC|Minimum latency|Max execution delay|Unsatisfied constraints|Run time:/' \
    "$d/jobs.txt" | cut -c1-170
  echo "-- WorkManager, unfinished work: job id | worker | state | delay s | interval s | enqueued | due | attempts | name"
  cat "$d/work.txt" 2>/dev/null || true
  echo "-- job history (last 6 of the app)"
  awk '/^ *Job history:/{f=1;next} f&&/^[A-Z]/{f=0} f' "$d/jobs.txt" | grep "$PKG" | tail -6 |
    sed -e 's/^ *//' -e "s#$PKG/androidx.work.impl.background.systemjob.SystemJobService##" | cut -c1-120 || true
  echo "-- notifications"
  awk -v pkg="pkg=$PKG " '/NotificationRecord\(/{f = index($0, pkg) > 0; if (f) {sub(/^ +/, ""); print substr($0, 1, 150)}}
    f && /^ +timeout=|android\.title=|mCreationTimeMs=/{sub(/^ +/, "   "); print substr($0, 1, 110)}' "$d/notif.txt"
  echo "-- enabled components"
  awk '/enabledComponents:/{f=1;next} f&&/^ +[a-z]+\./{print;next} {f=0}' "$d/package.txt"
}

brief() { uv run nrea clock-brief "$1"; }  # <dump folder>: the same in five lines
show="${CLOCK_RUN_SHOW:-summary}"  # what `dump` prints; `next`, `until` and `deliver-all` print `brief`

schedule_to() {  # <folder>: the alarms, and WorkManager's unfinished work
  local d="$1"
  dev dumpsys alarm >"$d/alarm.txt"
  # WorkManager's own table says which worker each job is. Read from a copy, without the input blobs.
  "$ADB" -s "$serial" shell "cat >/data/local/tmp/clock-run-work.sql" <<'SQL'
SELECT s.system_id, replace(w.worker_class_name, 'com.duolingo.', ''), w.state, w.initial_delay / 1000,
  w.interval_duration / 1000, datetime(w.last_enqueue_time / 1000, 'unixepoch', 'localtime'),
  datetime((w.last_enqueue_time + CASE WHEN w.interval_duration > 0 AND w.period_count > 0
    THEN w.interval_duration ELSE w.initial_delay END) / 1000, 'unixepoch', 'localtime'),
  w.run_attempt_count, (SELECT group_concat(n.name) FROM WorkName n WHERE n.work_spec_id = w.id)
FROM WorkSpec w LEFT JOIN SystemIdInfo s ON s.work_spec_id = w.id
WHERE w.state IN (0, 1, 4) ORDER BY s.system_id;
SQL
  dev "su 0 sh -c 'rm -rf /data/local/tmp/wm && mkdir /data/local/tmp/wm &&
    cp /data/data/$PKG/no_backup/androidx.work.workdb* /data/local/tmp/wm/ &&
    sqlite3 -separator \" | \" /data/local/tmp/wm/androidx.work.workdb </data/local/tmp/clock-run-work.sql'" \
    >"$d/work.txt" 2>&1 || true
}

dumps_in() { find "$1" -maxdepth 1 -type d -name '[0-9][0-9]*-*' 2>/dev/null | wc -l | tr -d ' '; }

dump() {  # <run_dir> <label>
  local run="$1" label="$2" n d
  mkdir -p "$run"
  n="$(dumps_in "$run")"
  d="$run/$(printf '%02d' $((n + 1)))-$label"; mkdir -p "$d"
  { echo "mac: $(date '+%F %T %Z') ($(date +%s))"
    echo "device: $(dev "date '+%F %T %Z'") ($(dev date +%s)), uptime $(dev cat /proc/uptime)"
  } >"$d/when.txt"
  schedule_to "$d"
  dev dumpsys jobscheduler >"$d/jobs.txt"
  dev dumpsys notification --noredact >"$d/notif.txt"
  dev dumpsys package "$PKG" >"$d/package.txt"
  "$ADB" -s "$serial" exec-out screencap -p >"$d/screen.png" 2>/dev/null || true
  "$show" "$d"
}

hop() {  # <run_dir> <label> <epoch> <settle>: the offline check, the move, then a dump
  local run="$1" label="$2" epoch="$3" settle="$4" now
  offline_or_refuse
  now="$(dev date +%s)"
  [[ "$epoch" =~ ^[0-9]+$ && "$now" =~ ^[0-9]+$ ]] || { echo "could not read the device's clock" >&2; exit 1; }
  (( epoch > now )) || { echo "REFUSED: the target is not after the device's clock." >&2; exit 4; }
  # A hop stands for hours, in which Android would have dropped the app's cached process. Drop it
  # the same way first: WorkManager sets its jobs against the new clock only when a process starts
  # (seen 2026-12-06: a process that outlived a hop kept its old delays). CLOCK_RUN_KEEP_PROCESS=1 skips this.
  [ "${CLOCK_RUN_KEEP_PROCESS:-0}" = 1 ] || dev am kill "$PKG" >/dev/null 2>&1 || true
  dev "su 0 date @$epoch" >/dev/null
  echo "clock moved +$(( (epoch - now) / 3600 )) h $(( (epoch - now) % 3600 / 60 )) min, to $(dev "date '+%F %T %Z'")"
  sleep "$settle"
  dump "$run" "$label"
}

look() {  # <run_dir>: sets stop_at, stop_label and stop_reason from the device as it is now; 1 if nothing is ahead
  local run="$1" line
  mkdir -p "$run/.look"
  schedule_to "$run/.look"
  line="$(uv run nrea clock-next "$run/.look")" || return $?
  IFS=$'\t' read -r stop_at stop_label stop_reason <<<"$line"
}

case "${1:-}" in
  guard)
    dev "su 0 sh -c '$add_block'" >/dev/null 2>&1 || true
    dev settings put global auto_time 0 >/dev/null
    offline_or_refuse
    echo "offline: airplane mode on, packet block in place, no ping, automatic time off"
    echo "device: $(dev "date '+%F %T %Z'")   mac: $(date '+%F %T %Z')";;
  dump) dump "${2:?run_dir}" "${3:?label}";;
  summary) summary "${2:?dump folder}";;
  step)
    run="${2:?run_dir}"; label="${3:?label}"; target="${4:?'YYYY-MM-DD HH:MM:SS', device-local}"; settle="${5:-20}"
    offline_or_refuse
    hop "$run" "$label" "$(dev "date -d '$target' +%s")" "$settle";;
  next)
    run="${2:?run_dir}"; settle="${3:-20}"; show=brief
    offline_or_refuse
    look "$run" || exit 5
    echo "next stop: $stop_reason"
    hop "$run" "$stop_label" "$stop_at" "$settle";;
  until)
    run="${2:?run_dir}"; target="${3:?'YYYY-MM-DD HH:MM:SS', device-local}"; max="${4:-12}"; settle="${5:-20}"; show=brief
    offline_or_refuse
    limit="$(dev "date -d '$target' +%s")"
    [[ "$limit" =~ ^[0-9]+$ ]] || { echo "could not read $target on the device" >&2; exit 1; }
    hops=0
    while :; do
      look "$run" || exit 5
      if (( stop_at > limit )); then
        echo "stopped after $hops hops: the next stop lies after $target ($stop_reason)"; break
      fi
      if (( hops >= max )); then
        echo "stopped after $hops hops, the limit; the next stop is: $stop_reason"; break
      fi
      echo "next stop: $stop_reason"
      hop "$run" "$stop_label" "$stop_at" "$settle"
      hops=$((hops + 1))
    done;;
  deliver)
    run="${2:?run_dir}"; label="${3:?label}"; file="${4:?payload or spec file}"
    kind="${5:-}"; variant="${6:-}"; settle="${7:-15}"
    offline_or_refuse
    sender="${NREA_FCM_SENDER:-$(sed -n 's/.*name="gcm_defaultSenderId">\([0-9]*\)<.*/\1/p' \
      workspace/android/*/jadx/resources/res/values/strings.xml 2>/dev/null | head -1)}"
    [ -n "$sender" ] || { echo "no sender id: set NREA_FCM_SENDER" >&2; exit 1; }
    now="$(dev date +%s)"
    [[ "$now" =~ ^[0-9]+$ ]] || { echo "could not read the device's clock" >&2; exit 1; }
    mkdir -p "$run/payloads"
    n="$(find "$run/payloads" -maxdepth 1 -name '*.sh' | wc -l | tr -d ' ')"
    script="$run/payloads/$(printf '%02d' $((n + 1)))-$label.sh"
    uv run nrea push-script "$file" ${kind:+--type "$kind"} ${variant:+--variant "$variant"} \
      --sender "$sender" --message-id "0:${now}$(printf '%06d' $((n + 1)))%nrea" --sent-ms "${now}000" \
      ${NREA_UID_FILE:+--uid-file "$NREA_UID_FILE"} >"$script" || { rm -f "$script"; exit 2; }
    # one row per delivery: the dump's folder, the kind, the variant, the device's clock, and the
    # line of the hooks' events file after which this delivery's events begin
    d="$(dumps_in "$run")"
    events="$([ -f "$run/frida-events.jsonl" ] && wc -l <"$run/frida-events.jsonl" | tr -d ' ' || true)"
    "$ADB" -s "$serial" push "$script" /data/local/tmp/nrea-deliver.sh >/dev/null
    dev "su 0 sh /data/local/tmp/nrea-deliver.sh"
    printf '%s\t%s\t%s\t%s\t%s\n' "$(printf '%02d' $((d + 1)))-$label" "${kind:-$(basename "$file")}" \
      "$variant" "$now" "$events" >>"$run/deliveries.tsv"
    echo "delivered ${kind:-$(basename "$file")}${variant:+ (variant $variant)} at $(dev "date '+%F %T %Z'")"
    sleep "$settle"
    dump "$run" "$label";;
  deliver-all)
    run="${2:?run_dir}"; file="${3:?spec file}"; settle="${4:-15}"
    offline_or_refuse
    listed="$(uv run nrea push-kinds "$file")" || exit 2
    while IFS=$'\t' read -r kind variants; do
      slug="$(printf '%s' "$kind" | tr -c 'A-Za-z0-9_' '-')"
      CLOCK_RUN_SHOW=brief "$0" deliver "$run" "$slug" "$file" "$kind" "" "$settle" </dev/null
      for ((v = 1; v <= variants; v++)); do
        CLOCK_RUN_SHOW=brief "$0" deliver "$run" "$slug-v$v" "$file" "$kind" "$v" "$settle" </dev/null
      done
    done <<<"$listed";;
  runjob)
    run="${2:?run_dir}"; label="${3:?label}"; job="${4:?job id}"; settle="${5:-15}"
    offline_or_refuse
    dev "cmd jobscheduler run -f $PKG $job"
    sleep "$settle"
    dump "$run" "$label";;
  *) sed -n '2,38p' "$0"; exit 1;;
esac
