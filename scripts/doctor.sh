#!/usr/bin/env bash
# Read-only inventory of the reverse-engineering toolchain. Changes nothing.
# It looks at the project-local toolchain first (scripts/env.sh), then at whatever else is on PATH.
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh

ok()   { printf '  \033[32mok\033[0m    %-22s %s\n' "$1" "$2"; }
bad()  { printf '  \033[31mMISS\033[0m  %-22s %s\n' "$1" "$2"; missing=$((missing+1)); }
warn() { printf '  \033[33mwarn\033[0m  %-22s %s\n' "$1" "$2"; }
missing=0

ver_ge() { [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n1)" = "$2" ]; }

echo "core"
command -v uv >/dev/null && ok uv "$(uv --version)" || bad uv "brew install uv"
if command -v node >/dev/null; then
  v="$(node -v | tr -d v)"; major="${v%%.*}"
  case "$major" in
    22) ver_ge "$v" 22.23.4 && ok node "$v" || bad node "$v < 22.23.4 (rea requirement)";;
    24) ver_ge "$v" 24.22.1 && ok node "$v" || bad node "$v < 24.22.1 (rea requirement)";;
    *)  ver_ge "$v" 26.12.1 && ok node "$v" || bad node "$v unsupported by rea (^22.23.4 || ^24.22.1 || >=26.12.1)";;
  esac
else bad node "scripts/bootstrap.sh core"; fi
command -v rea >/dev/null && ok rea "$(rea --version 2>/dev/null | head -n1)" || bad rea "scripts/bootstrap.sh core"

echo "android"
jh="${JAVA_HOME:-}"
[ -z "$jh" ] && /usr/libexec/java_home -v 17+ >/dev/null 2>&1 && jh="$(/usr/libexec/java_home -v 17+)"
if [ -n "$jh" ]; then
  [ -x "$jh/bin/javac" ] && ok jdk "$jh" || bad jdk "JRE only at $jh - need a full JDK (scripts/bootstrap.sh core)"
else bad jdk "scripts/bootstrap.sh core"; fi
jar="${REA_JADX_MCP_JAR:-$HOME/.local/share/rea/android/jadx-headless-mcp-0.8.0-all.jar}"
[ -f "$jar" ] && ok jadx-mcp-jar "$jar" || bad jadx-mcp-jar "scripts/bootstrap.sh core (pinned sha256)"
command -v jadx >/dev/null && ok jadx "$(jadx --version 2>/dev/null | head -n1)" || bad jadx "scripts/bootstrap.sh core (string search fallback)"
if command -v apktool >/dev/null; then
  av="$(apktool --version 2>/dev/null | head -n1)"
  ver_ge "$av" 2.9.3 && ok apktool "$av" || bad apktool "$av - need >= 2.9.3"
else bad apktool "scripts/bootstrap.sh core"; fi
command -v adb >/dev/null && ok adb "$(adb version | head -n1)" || bad adb "scripts/bootstrap.sh android"
sdk="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
[ -x "$sdk/emulator/emulator" ] && ok emulator "$sdk/emulator" || bad emulator "scripts/bootstrap.sh android"
[ -x "$sdk/cmdline-tools/latest/bin/sdkmanager" ] || command -v sdkmanager >/dev/null \
  && ok sdkmanager "present" || bad sdkmanager "scripts/bootstrap.sh android"

echo "traffic + runtime (optional but expected)"
command -v mitmdump >/dev/null && ok mitmproxy "$(mitmdump --version 2>/dev/null | head -n1)" || warn mitmproxy "scripts/bootstrap.sh traffic"
command -v frida >/dev/null && ok frida "$(frida --version 2>/dev/null)" || warn frida "scripts/bootstrap.sh traffic"
[ -d "/Applications/Google Chrome.app" ] && ok chrome "installed" || bad chrome "install Google Chrome"

echo "rea readiness"
if command -v rea >/dev/null; then
  rea doctor --provider jadx --json >/dev/null 2>&1 && ok "rea jadx" "ready" || warn "rea jadx" "run: rea doctor --provider jadx --json"
  rea inspect-adb-client >/dev/null 2>&1 && ok "rea adb" "ready" || warn "rea adb" "run: rea inspect-adb-client"
  rea inspect-apktool-client >/dev/null 2>&1 && ok "rea apktool" "ready" || warn "rea apktool" "run: rea inspect-apktool-client"
  grep -q '"rea"' "$HOME/.claude.json" 2>/dev/null && ok "rea mcp" "registered in ~/.claude.json" || warn "rea mcp" "run: rea setup --client claude_code"
fi

echo
if [ "$missing" -eq 0 ]; then echo "doctor: all required tools present"; else echo "doctor: $missing required tool(s) missing -> scripts/bootstrap.sh"; fi
exit 0
