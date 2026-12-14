#!/usr/bin/env bash
# One of the project's own Chrome profiles, started for a read of web pushes (Q-084).
# Unlike chrome-cdp.sh it opens no site: about:blank only, so nothing but the push service
# wakes the site's service worker, and the test user makes no visit.
#
#   scripts/webpush-chrome.sh start <profile-dir> <port> [held] [headless]
#       held: no network at all (a proxy nobody listens on, and no name resolution), for
#       setting things up before Chrome's push connection can start.
#       headless: no window at all, and notifications kept off the Mac's screen; for a
#       browser that stays online through a send hour. Stopped at once if it would show them.
#   scripts/webpush-chrome.sh status          every Chrome of the project that is running
#   scripts/webpush-chrome.sh stop <port>     ask that Chrome to quit, so it saves its files
#
# The profile holds the test user's session and its push subscription: it stays in workspace/.
# Chrome is started in the background and hidden, and no tool of the project raises its window.
set -euo pipefail
cd "$(dirname "$0")/.."
chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
node="${REA_NODE:-$(command -v node || echo "$HOME/.local/share/rea/node/bin/node")}"

case "${1:-}" in
  start)
    profile="${2:?profile dir}"; port="${3:?port}"; mode=online; headless=no
    for opt in "${@:4}"; do
      case "$opt" in
        held|online) mode="$opt" ;;
        headless) headless=yes ;;
        *) echo "unknown option: $opt (held, online, headless)" >&2; exit 2 ;;
      esac
    done
    case "$profile" in /*) ;; *) profile="$PWD/$profile" ;; esac
    [ -d "$profile" ] || mkdir -p "$profile"
    if curl -fsS "http://127.0.0.1:$port/json/version" >/dev/null 2>&1; then
      echo "port $port is in use: a Chrome is already there" >&2; exit 1
    fi
    # The last two switches keep Chrome from downloading its own components and models
    # (about 150 MB a profile); they are there for the disk and touch nothing of the push path.
    features=OptimizationGuideModelDownloading,OptimizationHintsFetching
    # Headless: no window and no Dock icon. Headless alone still hands a notification to macOS,
    # which shows it as a banner; with these two features off Chrome keeps it in its own message
    # center. `webpush-watch.mjs banners <port>` reads which of the two this Chrome chose.
    [ "$headless" = yes ] && features="$features,NativeNotifications,SystemNotifications"
    args=(--remote-debugging-port="$port" --remote-debugging-address=127.0.0.1
          --user-data-dir="$profile" --no-first-run --no-default-browser-check
          --disable-component-update --disable-features="$features")
    if [ "$mode" = held ]; then
      args+=(--proxy-server="http://127.0.0.1:9" --host-resolver-rules="MAP * ~NOTFOUND")
    fi
    # In the background and hidden (-g -j): the window must never come to the front of the
    # screen, which its owner is working on. The command says so if another app lost the front.
    front_before="$(lsappinfo front 2>/dev/null || true)"
    if [ "$headless" = yes ]; then
      nohup "$chrome" "${args[@]}" --headless=new about:blank >/dev/null 2>&1 &
      disown
    else
      open -g -j -n -a "/Applications/Google Chrome.app" --args "${args[@]}" about:blank
    fi
    for _ in $(seq 1 50); do
      curl -fsS "http://127.0.0.1:$port/json/version" >/dev/null 2>&1 && break
      sleep 0.2
    done
    hl=""; [ "$headless" = yes ] && hl=", headless"
    echo "$(date '+%Y-%m-%d %H:%M:%S') started ($mode$hl) on port $port: $(basename "$profile")"
    sleep 1
    if [ "$(lsappinfo front 2>/dev/null || true)" != "$front_before" ]; then
      echo "WARNING: the frontmost app changed during the start. Check that this did not take the screen." >&2
    fi
    # A headless Chrome that hands its notifications to macOS would show each push as a banner:
    # it is stopped here, before it can receive one.
    if [ "$headless" = yes ] && ! "$node" scripts/webpush-watch.mjs banners "$port"; then
      echo "STOPPING: this headless Chrome would show notifications on the screen." >&2
      "$node" scripts/webpush-watch.mjs close "$port" || true
      exit 1
    fi
    ;;
  status)
    pgrep -fl "Google Chrome.app/Contents/MacOS/Google Chrome --remote-debugging-port" \
      | sed -E 's/^([0-9]+) .*--remote-debugging-port=([0-9]+).*--user-data-dir=([^ ]+).*/pid \1 port \2 profile \3/' \
      | sed -E "s#$PWD/##" || true
    if ! pgrep -f "Google Chrome.app/Contents/MacOS/Google Chrome --remote-debugging-port" >/dev/null; then
      echo "no Chrome of the project is running"
    fi
    ;;
  stop)
    port="${2:?port}"
    "$node" scripts/webpush-watch.mjs close "$port"
    for _ in $(seq 1 50); do
      curl -fsS "http://127.0.0.1:$port/json/version" >/dev/null 2>&1 || { echo "gone"; exit 0; }
      sleep 0.2
    done
    echo "still answering on port $port" >&2; exit 1
    ;;
  *)
    sed -n '2,14p' "$0"; exit 2 ;;
esac
