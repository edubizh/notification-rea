#!/usr/bin/env bash
# Read what the rooted test install has saved: the streak, the day summaries, the saved user, the
# app's datastore records and its last-active record. The files are pulled into a private folder of
# the run (they hold the test user's id and stay in workspace/), and single fields are printed with
# every id masked (`nrea saved-fields`). Read-only on the device; safe offline and with a moved clock.
# Usage: scripts/saved-fields.sh <run_dir under workspace/> <label> [--all] [serial=emulator-5554]
#   -> <run_dir>/appdata/<label>/   the pulled files (private)
#      <run_dir>/writes-<label>.txt each file's write time on the device clock, names masked
#      <run_dir>/fields-<label>.txt what is printed
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh >/dev/null 2>&1
run="${1:?run_dir under workspace/}"; label="${2:?label}"; shift 2
all=(); serial="emulator-5554"
for arg in "$@"; do case "$arg" in --all) all=(--all);; *) serial="$arg";; esac; done
case "$run" in workspace/*) ;; *) echo "the run folder must be under workspace/ (the files hold an id)" >&2; exit 2;; esac
out="$run/appdata/$label"; mkdir -p "$out"
root=/data/data/com.duolingo
dev() { adb -s "$serial" shell "su 0 sh -c '$1'" | tr -d '\r'; }
list="$(dev "ls -d $root/files/res/v2/users/*/user_streak_states.json $root/files/res/v2/users/past_month/*/xpSummaries.json $root/files/res/v2/rest/2017-06-30/users/*.json $root/files/datastore/*.preferences_pb $root/shared_prefs/user_*_active_state.xml 2>/dev/null; true")"
for f in $list; do
  base="$(basename "$f")"
  case "$f" in
    */past_month/*) base="xpSummaries.json";;
    */rest/2017-06-30/users/*.json) base="saved-user.json";;
  esac
  adb -s "$serial" exec-out "su 0 cat '$f'" >"$out/$base"
  printf '%s\t%s\n' "$(dev "stat -c %Y '$f'")" "$base"
done | sort -n | while IFS=$'\t' read -r t b; do
  printf '%s  %s\n' "$(date -r "$t" '+%m-%d %H:%M:%S')" "$b"
done | sed -E 's/[0-9]{15}/<id>/g' >"$run/writes-$label.txt"
{
  echo "== $label: device clock $(adb -s "$serial" shell date '+%F\ %T\ %Z' | tr -d '\r'); the newest writes among the pulled files:"
  tail -8 "$run/writes-$label.txt"
  echo "== fields"
  uv run nrea saved-fields "$out" ${all[@]+"${all[@]}"}
} | tee "$run/fields-$label.txt"
