#!/usr/bin/env bash
# Read-only inventory of the reverse-engineering toolchain. Changes nothing.
set -uo pipefail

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
else bad node "brew install node@24"; fi
command -v rea >/dev/null && ok rea "$(rea --version 2>/dev/null | head -n1)" || bad rea "npm install --global rea-agents"

echo "android"
if /usr/libexec/java_home -v 17+ >/dev/null 2>&1; then
  jh="$(/usr/libexec/java_home -v 17+)"
  [ -x "$jh/bin/javac" ] && ok jdk "$jh" || bad jdk "JRE only at $jh - need a full JDK (temurin@21)"
else bad jdk "brew install --cask temurin@21"; fi
jar="${REA_JADX_MCP_JAR:-$HOME/.local/share/rea/android/jadx-headless-mcp-0.8.0-all.jar}"
[ -f "$jar" ] && ok jadx-mcp-jar "$jar" || bad jadx-mcp-jar "see docs/03-environment.md (pinned sha256)"
command -v jadx >/dev/null && ok jadx "$(jadx --version 2>/dev/null | head -n1)" || bad jadx "brew install jadx (string search fallback)"
if command -v apktool >/dev/null; then
  av="$(apktool --version 2>/dev/null | head -n1)"
  ver_ge "$av" 2.9.3 && ok apktool "$av" || bad apktool "$av - need >= 2.9.3"
else bad apktool "brew install apktool"; fi
command -v adb >/dev/null && ok adb "$(adb version | head -n1)" || bad adb "brew install --cask android-platform-tools"
sdk="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
[ -x "$sdk/emulator/emulator" ] && ok emulator "$sdk/emulator" || bad emulator "scripts/emulator.sh create installs it (needs sdkmanager)"
[ -x "$sdk/cmdline-tools/latest/bin/sdkmanager" ] || command -v sdkmanager >/dev/null \
  && ok sdkmanager "present" || bad sdkmanager "brew install --cask android-commandlinetools"

echo "traffic + runtime (optional but expected)"
command -v mitmdump >/dev/null && ok mitmproxy "$(mitmdump --version 2>/dev/null | head -n1)" || warn mitmproxy "brew install --cask mitmproxy"
command -v frida >/dev/null && ok frida "$(frida --version 2>/dev/null)" || warn frida "uv tool install frida-tools"
[ -d "/Applications/Google Chrome.app" ] && ok chrome "installed" || bad chrome "install Google Chrome"

echo "rea readiness"
if command -v rea >/dev/null; then
  rea doctor --provider jadx --json >/dev/null 2>&1 && ok "rea jadx" "ready" || warn "rea jadx" "run: rea doctor --provider jadx --json"
  rea inspect-adb-client >/dev/null 2>&1 && ok "rea adb" "ready" || warn "rea adb" "run: rea inspect-adb-client"
  rea inspect-apktool-client >/dev/null 2>&1 && ok "rea apktool" "ready" || warn "rea apktool" "run: rea inspect-apktool-client"
  grep -q '"rea"' "$HOME/.claude.json" 2>/dev/null && ok "rea mcp" "registered in ~/.claude.json" || warn "rea mcp" "run: rea setup --client claude_code"
fi

echo
if [ "$missing" -eq 0 ]; then echo "doctor: all required tools present"; else echo "doctor: $missing required tool(s) missing -> make bootstrap"; fi
exit 0
