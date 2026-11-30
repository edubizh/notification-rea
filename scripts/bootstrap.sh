#!/usr/bin/env bash
# Installs the RE toolchain on macOS (arm64). Asks before every install. Idempotent.
# Non-interactive: BOOTSTRAP_YES=1 scripts/bootstrap.sh
set -euo pipefail
cd "$(dirname "$0")/.."

ask() {
  [ "${BOOTSTRAP_YES:-0}" = 1 ] && return 0
  read -r -p "$1 [y/N] " reply </dev/tty; [[ "$reply" =~ ^[Yy]$ ]]
}
have() { command -v "$1" >/dev/null 2>&1; }

command -v brew >/dev/null || { echo "Homebrew is required: https://brew.sh"; exit 1; }

# Node: rea needs ^22.23.4 || ^24.22.1 || >=26.12.1. Upgrading node affects other projects - ask.
if scripts/doctor.sh | grep -qE 'MISS.*node'; then
  ask "Node is missing/too old for rea. Install node@24 via Homebrew and put it first on PATH?" && {
    brew install node@24
    echo "Add to your shell profile:  export PATH=\"$(brew --prefix node@24)/bin:\$PATH\""
    export PATH="$(brew --prefix node@24)/bin:$PATH"
  }
fi

/usr/libexec/java_home -v 17+ >/dev/null 2>&1 || { ask "Install Temurin 21 JDK?" && brew install --cask temurin@21; }
have jadx    || { ask "Install jadx (CLI, for string search)?" && brew install jadx; }
have apktool || { ask "Install apktool?" && brew install apktool; }
have adb     || { ask "Install Android platform-tools (adb)?" && brew install --cask android-platform-tools; }
have sdkmanager || [ -x "${ANDROID_HOME:-$HOME/Library/Android/sdk}/cmdline-tools/latest/bin/sdkmanager" ] \
  || { ask "Install Android command-line tools (sdkmanager/avdmanager)?" && brew install --cask android-commandlinetools; }
have mitmdump || { ask "Install mitmproxy?" && brew install --cask mitmproxy; }
have frida    || { ask "Install frida-tools (uv tool)?" && uv tool install frida-tools; }

jar_dir="$HOME/.local/share/rea/android"; jar="$jar_dir/jadx-headless-mcp-0.8.0-all.jar"
sha=4b9a01c23845c123c217840182d2b5f2c26a7ca20dec3d08810b310fc80a2372
if [ ! -f "$jar" ] && ask "Download pinned jadx-headless-mcp 0.8.0 jar (sha256-verified)?"; then
  mkdir -p "$jar_dir"
  curl -fL -o "$jar.part" https://github.com/1013503897/jadx-headless-mcp/releases/download/v0.8.0/jadx-headless-mcp-0.8.0-all.jar
  echo "$sha  $jar.part" | shasum -a 256 -c - && mv "$jar.part" "$jar"
fi

if ! have rea && ask "Install rea-agents globally (npm) and register it with Claude Code?"; then
  npm install --global rea-agents
  rea setup --client claude_code
fi
if have rea; then
  rea config --set REA_JADX_MCP_JAR="$jar" || true
  /usr/libexec/java_home -v 21 >/dev/null 2>&1 && rea config --set JAVA_HOME="$(/usr/libexec/java_home -v 21)" || true
fi

uv sync
make hooks
echo; scripts/doctor.sh
echo "Next: source scripts/env.sh, restart Claude Code, then scripts/emulator.sh create"
