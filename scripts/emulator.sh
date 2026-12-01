#!/usr/bin/env bash
# Android emulator helper for the investigation (macOS arm64).
#   duo-play : API 35, Google Play image  -> realistic unrooted behavior, real clock, online (no Play sign-in)
#   duo-root : API 33, Google APIs image  -> rootable + GMS (FCM works), writable system for the CA,
#              Frida, clock experiments. API 33 = Android 13 (POST_NOTIFICATIONS exists) and the CA
#              store is still under /system (API 34+ moved it into an APEX).
# Usage: scripts/emulator.sh create [duo-root|duo-play] | start <avd> | install-ca | proxy on|off
#        | clock +<hours>|reset | pull-apk [serial] | serial <avd>
# The emulator runs headless. Set EMU_WINDOW=1 to show its window.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
PKG=com.duolingo
sdkm() { if command -v sdkmanager >/dev/null; then sdkmanager --sdk_root="$ANDROID_HOME" "$@"; else "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" "$@"; fi; }
avdm() { if command -v avdmanager >/dev/null; then avdmanager "$@"; else "$ANDROID_HOME/cmdline-tools/latest/bin/avdmanager" "$@"; fi; }
IMG_PLAY="system-images;android-35;google_apis_playstore;arm64-v8a"
IMG_ROOT="system-images;android-33;google_apis;arm64-v8a"

serial_of() { # first running emulator whose avd name matches $1
  for s in $(adb devices | awk '/^emulator-/{print $1}'); do
    [ "$(adb -s "$s" emu avd name 2>/dev/null | head -n1 | tr -d '\r')" = "$1" ] && { echo "$s"; return; }
  done; return 1
}

case "${1:-}" in
  create)  # one AVD per call, because each image and AVD costs several GB. Default: duo-root.
    avd="${2:-duo-root}"
    case "$avd" in
      duo-root) img="$IMG_ROOT";;
      duo-play) img="$IMG_PLAY";;
      *) echo "unknown avd: $avd (use duo-root or duo-play)"; exit 1;;
    esac
    mkdir -p "$ANDROID_HOME"
    yes | sdkm --licenses >/dev/null || true
    sdkm "platform-tools" "emulator" "$img"
    avdm list avd | grep -q "Name: $avd" || echo no | avdm create avd -n "$avd" -k "$img" -d pixel_7
    echo "created $avd. start with: scripts/emulator.sh start $avd";;
  start)
    avd="${2:?avd name}"; extra=(-no-audio)
    [ "${EMU_WINDOW:-0}" = 1 ] || extra+=(-no-window)
    [ "$avd" = duo-root ] && extra+=(-writable-system)
    nohup emulator -avd "$avd" -no-snapshot-save -no-boot-anim "${extra[@]}" >"workspace/emulator-$avd.log" 2>&1 &
    echo "booting $avd (log: workspace/emulator-$avd.log)"; adb wait-for-device
    until [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; do sleep 2; done
    echo "booted";;
  serial) serial_of "${2:?avd}";;
  install-ca)
    s="$(serial_of duo-root)"; ca="$HOME/.mitmproxy/mitmproxy-ca-cert.pem"
    [ -f "$ca" ] || { echo "run mitmdump once to generate $ca"; exit 1; }
    h="$(openssl x509 -inform PEM -subject_hash_old -in "$ca" | head -n1)"
    cp "$ca" "workspace/$h.0"
    adb -s "$s" root; sleep 2
    adb -s "$s" shell avbctl disable-verification >/dev/null 2>&1 || adb -s "$s" disable-verity || true
    adb -s "$s" reboot; adb -s "$s" wait-for-device; sleep 10; adb -s "$s" root; sleep 2
    adb -s "$s" remount
    adb -s "$s" push "workspace/$h.0" "/system/etc/security/cacerts/$h.0"
    adb -s "$s" shell chmod 644 "/system/etc/security/cacerts/$h.0"
    adb -s "$s" reboot; echo "CA installed as system cert ($h.0); emulator rebooting";;
  proxy)
    s="$(serial_of duo-root)"
    if [ "${2:-}" = on ]; then adb -s "$s" shell settings put global http_proxy 10.0.2.2:8080
    else adb -s "$s" shell settings put global http_proxy :0; fi
    adb -s "$s" shell settings get global http_proxy;;
  clock)
    s="$(serial_of duo-root)"; adb -s "$s" root >/dev/null; sleep 1
    if [ "${2:-}" = reset ]; then adb -s "$s" shell settings put global auto_time 1; echo "auto time restored"; exit 0; fi
    hours="${2#+}"; adb -s "$s" shell settings put global auto_time 0
    now="$(adb -s "$s" shell date +%s | tr -d '\r')"; target=$((now + hours*3600))
    stamp="$(date -r "$target" +%m%d%H%M%Y.%S)"
    adb -s "$s" shell date "$stamp" && echo "device clock -> $(adb -s "$s" shell date | tr -d '\r') (verify alarms with dumpsys alarm)";;
  pull-apk)  # fallback; prefer rea pull_adb_package (digests every split)
    s="${2:-$(serial_of duo-play)}"
    ver="$(adb -s "$s" shell dumpsys package $PKG | awk -F= '/versionName/{print $2; exit}' | tr -d '\r')"
    dest="workspace/android/$ver/apks"; mkdir -p "$dest"
    for p in $(adb -s "$s" shell pm path $PKG | sed 's/package://' | tr -d '\r'); do adb -s "$s" pull "$p" "$dest/"; done
    shasum -a 256 "$dest"/*.apk; echo "pulled $PKG $ver -> $dest";;
  *) sed -n '2,12p' "$0"; exit 1;;
esac
