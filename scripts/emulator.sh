#!/usr/bin/env bash
# Android emulator helper for the investigation (macOS arm64).
#   duo-play : API 35, Google Play image  -> realistic unrooted behavior, real clock, online (no Play sign-in)
#   duo-root : API 33, Google APIs image  -> rootable + GMS (FCM works), writable system for the CA,
#              Frida, clock experiments. API 33 = Android 13 (POST_NOTIFICATIONS exists) and the CA
#              store is still under /system (API 34+ moved it into an APEX).
#   duo-root2: the same image as duo-root -> a second rooted phone with a device identity of its
#              own, for a fresh install while duo-root's install must stay as it is. Never both up.
# Usage: scripts/emulator.sh create [duo-root|duo-root2|duo-play] | start <avd> | ca-mount | install-ca
#        | proxy on|off | net on|off | clock +<n>[h|d]|reset | pull-apk [serial] | serial <avd>
# ca-mount, install-ca, proxy, net and clock address duo-root unless EMU_AVD names another AVD
# (EMU_AVD=duo-root2 scripts/emulator.sh net on).
# The device runs in the Mac's timezone unless EMU_TZ names another one (e.g. EMU_TZ=Europe/Paris).
# EMU_HOLD_NET=1 with `start` boots with the network held back (nothing leaves the device, then
# airplane mode), so that hooks can be attached before Firebase delivers what it queued; `net on` connects.
# The emulator runs headless. Set EMU_WINDOW=1 to show its window.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
PKG=com.duolingo
sdkm() { if command -v sdkmanager >/dev/null; then sdkmanager --sdk_root="$ANDROID_HOME" "$@"; else "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" "$@"; fi; }
avdm() { if command -v avdmanager >/dev/null; then avdmanager "$@"; else "$ANDROID_HOME/cmdline-tools/latest/bin/avdmanager" "$@"; fi; }
IMG_PLAY="system-images;android-35;google_apis_playstore;arm64-v8a"
IMG_ROOT="system-images;android-33;google_apis;arm64-v8a"
AVD="${EMU_AVD:-duo-root}"  # the AVD that ca-mount, install-ca, proxy, net and clock address

serial_of() { # first running emulator whose avd name matches $1
  for s in $(adb devices | awk '/^emulator-/{print $1}'); do
    [ "$(adb -s "$s" emu avd name 2>/dev/null | head -n1 | tr -d '\r')" = "$1" ] && { echo "$s"; return; }
  done; return 1
}
# Drop everything the guest sends, except loopback and adb, from the first seconds of a boot: adbd
# answers before Android's network stack is up. The rules do not survive a reboot.
guard='iptables -w -C OUTPUT ! -o lo -j DROP 2>/dev/null || { iptables -w -I OUTPUT ! -o lo -j DROP
  iptables -w -I OUTPUT -p tcp --sport 5555 -j ACCEPT; }
  ip6tables -w -C OUTPUT ! -o lo -j DROP 2>/dev/null || ip6tables -w -I OUTPUT ! -o lo -j DROP
  iptables -w -C OUTPUT ! -o lo -j DROP && ip6tables -w -C OUTPUT ! -o lo -j DROP'
unguard='iptables -w -D OUTPUT ! -o lo -j DROP; iptables -w -D OUTPUT -p tcp --sport 5555 -j ACCEPT
  ip6tables -w -D OUTPUT ! -o lo -j DROP'
guard_net() { for _ in $(seq 80); do adb shell "su 0 sh -c '$guard'" >/dev/null 2>&1 && return 0; sleep 0.5; done; return 1; }
offline() { ! adb shell ping -c 1 -W 2 8.8.8.8 >/dev/null 2>&1; }

case "${1:-}" in
  create)  # one AVD per call, because each image and AVD costs several GB. Default: duo-root.
    avd="${2:-duo-root}"
    case "$avd" in
      duo-root|duo-root2) img="$IMG_ROOT";;
      duo-play) img="$IMG_PLAY";;
      *) echo "unknown avd: $avd (use duo-root, duo-root2 or duo-play)"; exit 1;;
    esac
    mkdir -p "$ANDROID_HOME"
    # Nothing is downloaded when the tools and the image are on disk: sdkmanager would also move
    # an installed emulator to a newer revision, and the saved snapshots belong to this one.
    if [ -x "$ANDROID_HOME/platform-tools/adb" ] && [ -x "$ANDROID_HOME/emulator/emulator" ] &&
       [ -d "$ANDROID_HOME/$(echo "$img" | tr ';' '/')" ]; then
      echo "the tools and $img are on disk: nothing to download"
    else
      yes | sdkm --licenses >/dev/null || true
      sdkm "platform-tools" "emulator" "$img"
    fi
    avdm list avd | grep -q "Name: $avd" || echo no | avdm create avd -n "$avd" -k "$img" -d pixel_7
    echo "created $avd. start with: scripts/emulator.sh start $avd";;
  start)
    avd="${2:?avd name}"; extra=(-no-audio)
    [ "${EMU_WINDOW:-0}" = 1 ] || extra+=(-no-window)
    [ "$avd" = duo-root ] && extra+=(-writable-system)
    nohup emulator -avd "$avd" -no-snapshot-save -no-boot-anim "${extra[@]}" >"workspace/emulator-$avd.log" 2>&1 &
    echo "booting $avd (log: workspace/emulator-$avd.log)"; adb wait-for-device
    if [ "${EMU_HOLD_NET:-0}" = 1 ]; then
      guard_net || { echo "could not hold the network back; power the emulator off"; exit 1; }
      echo "network held back from the start of the boot"
    fi
    # The emulator's own -timezone flag had no effect on this image, and Android's automatic zone
    # must be off: the emulator names the Mac's zone to the phone in a form Android cannot read when
    # the zone id has three parts, and the phone then falls back to GMT (seen 2026-12-02, 19:01).
    # So: the zone as a property before Android starts, automatic zone off as soon as the settings
    # service answers (before the phone app reads the emulator's signal), and the zone again after boot.
    tz="${EMU_TZ:-$(readlink /etc/localtime | sed 's#.*/zoneinfo/##')}"
    [ -n "$tz" ] && adb shell "su 0 setprop persist.sys.timezone '$tz'" >/dev/null 2>&1 || true
    until [ "$(adb shell settings get global auto_time_zone 2>/dev/null | tr -d '\r')" = 0 ]; do
      adb shell settings put global auto_time_zone 0 >/dev/null 2>&1 || true; sleep 0.5
    done
    until [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; do sleep 2; done
    [ -n "$tz" ] && adb shell cmd alarm set-timezone "$tz" >/dev/null 2>&1 || true
    if [ "${EMU_HOLD_NET:-0}" = 1 ]; then  # from here airplane mode holds it; `net on` ends it
      adb shell cmd connectivity airplane-mode enable; sleep 3
      adb shell "su 0 sh -c '$unguard'" >/dev/null 2>&1 || true
      offline && echo "offline: airplane mode is on (scripts/emulator.sh net on to connect)" ||
        echo "WARNING: the device still reaches the network"
    fi
    echo "booted (device timezone: $(adb shell getprop persist.sys.timezone | tr -d '\r'))";;
  net)  # net off | net on: airplane mode, the way a phone leaves and joins the network
    s="$(serial_of "$AVD")"
    case "${2:-}" in
      off) adb -s "$s" shell cmd connectivity airplane-mode enable;;
      on) adb -s "$s" shell cmd connectivity airplane-mode disable;;
      *) echo "usage: net on|off"; exit 1;;
    esac
    echo "airplane mode: $(adb -s "$s" shell cmd connectivity airplane-mode | tr -d '\r')";;
  serial) serial_of "${2:?avd}";;
  install-ca)
    s="$(serial_of "$AVD")"; ca="$HOME/.mitmproxy/mitmproxy-ca-cert.pem"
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
  ca-mount)
    # The mitmproxy CA in the system store by way of a tmpfs over the store's folder. Nothing is
    # written to the system image and nothing reboots; a reboot or a snapshot load takes it away.
    # Works on API 33 (from Android 14 the store is in an APEX, which this does not reach). The
    # mount is made in the root mount namespace and reaches running apps; the last lines show it
    # in the namespace of each process named in EMU_CA_CHECK.
    s="$(serial_of "$AVD")"; ca="$HOME/.mitmproxy/mitmproxy-ca-cert.pem"
    [ -f "$ca" ] || { echo "run mitmdump once to generate $ca"; exit 1; }
    h="$(openssl x509 -inform PEM -subject_hash_old -in "$ca" | head -n1)"
    cat >workspace/ca-mount.device.sh <<'EOS'
set -e
d=/system/etc/security/cacerts; h="$1"; t=/data/local/tmp
if grep -q " $d tmpfs " /proc/mounts; then echo "a tmpfs is already over $d"
else
  before="$(ls $d | wc -l)"
  rm -rf $t/ca-copy; mkdir -m 700 $t/ca-copy; cp $d/* $t/ca-copy/
  mount -t tmpfs tmpfs $d
  cp $t/ca-copy/* $d/; rm -rf $t/ca-copy
  echo "tmpfs mounted over $d ($before certificates copied back)"
fi
cp $t/$h.0 $d/$h.0
chown root:root $d $d/*; chmod 755 $d; chmod 644 $d/*
chcon u:object_r:system_file:s0 $d $d/*
echo "in the store now: $(ls $d | wc -l), ours: $(ls -Z $d/$h.0)"
EOS
    adb -s "$s" push "$ca" "/data/local/tmp/$h.0" >/dev/null
    adb -s "$s" push workspace/ca-mount.device.sh /data/local/tmp/ca-mount.sh >/dev/null
    adb -s "$s" shell "su 0 sh /data/local/tmp/ca-mount.sh $h"
    for p in ${EMU_CA_CHECK:-com.duolingo com.google.android.gms.persistent}; do
      for pid in $(adb -s "$s" shell "su 0 pidof $p" | tr -d '\r'); do
        n="$(adb -s "$s" shell "su 0 grep -c 'security/cacerts .*tmpfs' /proc/$pid/mountinfo" | tr -d '\r')"
        echo "$p (pid $pid): tmpfs over the store in its namespace: $n"
      done
    done;;
  proxy)
    s="$(serial_of "$AVD")"
    if [ "${2:-}" = on ]; then adb -s "$s" shell settings put global http_proxy 10.0.2.2:8080
    else adb -s "$s" shell settings put global http_proxy :0; fi
    adb -s "$s" shell settings get global http_proxy;;
  clock)  # clock +<n>[h|d] | clock reset
    # The device clock is set by Unix time, so the Mac's and the device's timezones cannot skew it.
    # Setting the clock needs adb root. adb stays root until `clock reset`, and while it is root
    # `cmd notification post` from the shell fails silently.
    s="$(serial_of "$AVD")"; adb -s "$s" root >/dev/null; sleep 1
    if [ "${2:-}" = reset ]; then
      adb -s "$s" shell "date @$(date +%s)" >/dev/null
      adb -s "$s" shell settings put global auto_time 1
      adb -s "$s" unroot >/dev/null 2>&1 || true
      adb -s "$s" wait-for-device
      echo "automatic time restored: $(adb -s "$s" shell date | tr -d '\r')"; exit 0
    fi
    amount="${2:?+<n>[h|d] or reset}"; amount="${amount#+}"; unit=3600
    case "$amount" in *d) unit=86400; amount="${amount%d}";; *h) amount="${amount%h}";; esac
    [[ "$amount" =~ ^[0-9]+$ ]] || { echo "usage: clock +<n>[h|d] | clock reset"; exit 1; }
    adb -s "$s" shell settings put global auto_time 0
    now="$(adb -s "$s" shell date +%s | tr -d '\r')"
    adb -s "$s" shell "date @$((now + amount * unit))" >/dev/null
    echo "device clock moved $((amount * unit / 3600)) h forward: $(adb -s "$s" shell date | tr -d '\r')";;
  pull-apk)  # fallback; prefer rea pull_adb_package (digests every split)
    s="${2:-$(serial_of duo-play)}"
    ver="$(adb -s "$s" shell dumpsys package $PKG | awk -F= '/versionName/{print $2; exit}' | tr -d '\r')"
    dest="workspace/android/$ver/apks"; mkdir -p "$dest"
    for p in $(adb -s "$s" shell pm path $PKG | sed 's/package://' | tr -d '\r'); do adb -s "$s" pull "$p" "$dest/"; done
    shasum -a 256 "$dest"/*.apk; echo "pulled $PKG $ver -> $dest";;
  *) sed -n '2,12p' "$0"; exit 1;;
esac
