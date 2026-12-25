#!/usr/bin/env bash
# Capture duo-root's traffic with mitmproxy: a HAR written on exit and then sanitized, and a log
# of hosts and TLS outcomes (scripts/mitm-tls-log.py) that holds no path and no body.
# Usage: scripts/mitm.sh <name>         in the foreground (ctrl-c stops it and sanitizes)
#        scripts/mitm.sh start <name>   detached, so that it outlives the call that starts it
#        scripts/mitm.sh stop <name>    ends it cleanly, then sanitizes
#        scripts/mitm.sh hosts <name>   the hosts asked for and how each handshake ended
# Around it: scripts/emulator.sh ca-mount, then proxy on ... proxy off.
#
# The proxy listens on the Mac's loopback only, which the emulator reaches as 10.0.2.2. It opens
# the TLS of Duolingo's hosts only and passes every other connection through untouched, Google's
# included, so Play services and Firebase are not disturbed. mitmproxy matches MITM_ALLOW against
# host:port, so a pattern that ends at the host name matches nothing.
# MITM_LITERALS: values for `nrea sanitize-har --literal`, space separated (the test user's id).
set -euo pipefail
cd "$(dirname "$0")/.."
dir="workspace/traffic"; mkdir -p "$dir"
allow="${MITM_ALLOW:-(^|\.)duolingo\.(com|cn):443$|(^|\.)duolingo-cdn\.com:443$}"
port="${MITM_PORT:-8080}"

mitm() {  # mitm <name>: sets MITM to the mitmdump command line of one capture
  MITM=(mitmdump --listen-host 127.0.0.1 --listen-port "$port" --set block_global=false
    --set flow_detail=0 --set "hardump=$dir/$1.raw.har" -s scripts/mitm-tls-log.py
    --set "tlslog=$dir/$1.tls.jsonl" --allow-hosts "$allow")
}
sanitize() {  # sanitize <name>
  local lits=() v
  for v in ${MITM_LITERALS:-}; do lits+=(--literal "$v"); done
  [ -f "$dir/$1.raw.har" ] || { echo "no capture at $dir/$1.raw.har"; return 1; }
  uv run nrea sanitize-har "$dir/$1.raw.har" "$dir/$1.sanitized.har" ${lits[@]+"${lits[@]}"}
  echo "use $dir/$1.sanitized.har for analysis and agents; the raw file is private"
}

case "${1:?capture name, or start|stop|hosts <name>}" in
  start)
    name="${2:?capture name}"
    [ -e "$dir/$name.raw.har" ] && { echo "$dir/$name.raw.har exists: pick a new name"; exit 1; }
    nohup scripts/mitm.sh _run "$name" >"$dir/$name.mitm.log" 2>&1 &
    echo $! >"$dir/$name.pid"
    for _ in $(seq 40); do
      nc -z 127.0.0.1 "$port" 2>/dev/null && { echo "proxy up on 127.0.0.1:$port ($name)"; exit 0; }
      sleep 0.5
    done
    echo "the proxy did not come up; see $dir/$name.mitm.log"; exit 1;;
  _run) mitm "$2"; exec "${MITM[@]}";;
  stop)  # TERM, not INT: a shell without job control starts its background jobs with INT ignored
    name="${2:?capture name}"; pid="$(cat "$dir/$name.pid")"
    kill -TERM "$pid" 2>/dev/null || echo "process $pid is not running"
    for _ in $(seq 60); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
    rm -f "$dir/$name.pid"; sanitize "$name";;
  hosts) python3 scripts/mitm-tls-log.py "$dir/${2:?capture name}.tls.jsonl";;
  *)
    trap 'echo; sanitize "$1"' EXIT
    echo "proxy on 127.0.0.1:$port -> $dir/$1.raw.har  (ctrl-c to stop and sanitize)"
    mitm "$1"; "${MITM[@]}";;
esac
