#!/usr/bin/env bash
# Installs the reverse-engineering toolchain on macOS (arm64).
#
# It is project-local on purpose. It does not touch Homebrew's Node, it does not edit the shell
# profile, and it needs no sudo. Everything lands in $REA_TOOLS (default ~/.local/share/rea) or in
# $ANDROID_HOME (default ~/Library/Android/sdk). scripts/env.sh puts those on PATH for this project
# only. Homebrew installs nothing here. Its public metadata API is only the source of the pinned
# URL and sha256 for the Android command-line tools. jadx and apktool come from their GitHub
# releases, with the sha256 digest that GitHub publishes for each asset.
# Every download is verified against a sha256 from its publisher, GitHub or Homebrew.
#
# Usage: scripts/bootstrap.sh [core] [android] [traffic]      (no argument = core android)
#   core     Node 24 LTS, Temurin 21 JDK, jadx, apktool, the pinned JADX MCP jar, rea-agents
#   android  Android command-line tools, then the SDK packages and the duo-root AVD
#   traffic  mitmproxy and frida-tools (uv tools)
# Idempotent: anything already present is skipped.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
mkdir -p "$REA_TOOLS/bin"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

say() { printf '\n== %s\n' "$*"; }
fetch() { curl -fsSL --retry 3 -o "$2" "$1"; }
verify() { # verify <sha256> <file>
  echo "$1  $2" | shasum -a 256 -c - >/dev/null || { echo "sha256 mismatch for $2" >&2; exit 1; }
}
field() { # field <json file> <key>... : walk a JSON document and print the value
  uv run --quiet python - "$@" <<'PY'
import json
import sys

node = json.load(open(sys.argv[1]))
for key in sys.argv[2:]:
    node = node[int(key)] if isinstance(node, list) else node[key]
print(node)
PY
}

gh_asset() { # gh_asset <owner/repo> <asset name regex> : print "<url> <sha256> <tag>" for the latest release
  fetch "https://api.github.com/repos/$1/releases/latest" "$tmp/gh.json"
  uv run --quiet python - "$tmp/gh.json" "$2" <<'PY'
import json
import re
import sys

release = json.load(open(sys.argv[1]))
for asset in release["assets"]:
    if re.fullmatch(sys.argv[2], asset["name"]):
        digest = asset.get("digest") or ""
        if not digest.startswith("sha256:"):
            sys.exit(f"no sha256 digest published for {asset['name']}")
        print(asset["browser_download_url"], digest.removeprefix("sha256:"), release["tag_name"])
        break
else:
    sys.exit(f"no release asset matches {sys.argv[2]}")
PY
}

install_node() {
  if [ -x "$REA_TOOLS/node/bin/node" ]; then
    echo "node: $("$REA_TOOLS/node/bin/node" -v) already in $REA_TOOLS/node"; return
  fi
  say "Node 24 LTS (project-local; Homebrew's node is left alone)"
  fetch https://nodejs.org/dist/latest-v24.x/SHASUMS256.txt "$tmp/node.sums"
  local line file sha ver
  line="$(grep -E '  node-v24\.[0-9]+\.[0-9]+-darwin-arm64\.tar\.gz$' "$tmp/node.sums")"
  sha="${line%% *}"; file="${line##* }"
  ver="${file#node-}"; ver="${ver%-darwin-arm64.tar.gz}"
  fetch "https://nodejs.org/dist/$ver/$file" "$tmp/$file"
  verify "$sha" "$tmp/$file"
  rm -rf "$REA_TOOLS/node-$ver"; mkdir -p "$REA_TOOLS/node-$ver"
  tar -xzf "$tmp/$file" -C "$REA_TOOLS/node-$ver" --strip-components 1
  ln -sfn "node-$ver" "$REA_TOOLS/node"
  echo "node: $ver -> $REA_TOOLS/node"
}

install_jdk() {
  local home="$REA_TOOLS/jdk-21/Contents/Home"
  if [ -x "$home/bin/javac" ]; then echo "jdk: already in $home"; return; fi
  say "Temurin 21 JDK (project-local tarball, no sudo)"
  fetch "https://api.adoptium.net/v3/assets/latest/21/hotspot?architecture=aarch64&image_type=jdk&os=mac&vendor=eclipse" "$tmp/jdk.json"
  local url sha
  url="$(field "$tmp/jdk.json" 0 binary package link)"
  sha="$(field "$tmp/jdk.json" 0 binary package checksum)"
  fetch "$url" "$tmp/jdk.tar.gz"
  verify "$sha" "$tmp/jdk.tar.gz"
  rm -rf "$REA_TOOLS/jdk-21"; mkdir -p "$REA_TOOLS/jdk-21"
  tar -xzf "$tmp/jdk.tar.gz" -C "$REA_TOOLS/jdk-21" --strip-components 1
  [ -x "$home/bin/javac" ] || { echo "jdk: unexpected archive layout" >&2; exit 1; }
  echo "jdk: $("$home/bin/java" -version 2>&1 | head -n1) -> $home"
}

install_jadx() {
  if [ -x "$REA_TOOLS/bin/jadx" ]; then echo "jadx: already installed"; return; fi
  say "jadx CLI (string-search fallback)"
  local pin url sha ver
  pin="$(gh_asset skylot/jadx 'jadx-[0-9.]+\.zip')"
  read -r url sha ver <<<"$pin"
  ver="${ver#v}"
  fetch "$url" "$tmp/jadx.zip"
  verify "$sha" "$tmp/jadx.zip"
  rm -rf "$REA_TOOLS/jadx-$ver"; mkdir -p "$REA_TOOLS/jadx-$ver"
  unzip -q "$tmp/jadx.zip" -d "$REA_TOOLS/jadx-$ver"
  [ -f "$REA_TOOLS/jadx-$ver/bin/jadx" ] || { echo "jadx: unexpected archive layout" >&2; exit 1; }
  chmod +x "$REA_TOOLS/jadx-$ver/bin/jadx"
  ln -sfn "../jadx-$ver/bin/jadx" "$REA_TOOLS/bin/jadx"
  echo "jadx: $ver -> $REA_TOOLS/bin/jadx"
}

install_apktool() {
  if [ -x "$REA_TOOLS/bin/apktool" ]; then echo "apktool: already installed"; return; fi
  say "apktool"
  local pin url sha ver
  pin="$(gh_asset iBotPeaches/Apktool 'apktool_[0-9.]+\.jar')"
  read -r url sha ver <<<"$pin"
  ver="${ver#v}"
  case "$ver" in 3.0.0 | 3.0.1) echo "apktool $ver has known CVEs; refusing" >&2; exit 1 ;; esac
  fetch "$url" "$tmp/apktool.jar"
  verify "$sha" "$tmp/apktool.jar"
  mkdir -p "$REA_TOOLS/apktool-$ver"
  mv "$tmp/apktool.jar" "$REA_TOOLS/apktool-$ver/apktool.jar"
  cat >"$REA_TOOLS/bin/apktool" <<EOF
#!/usr/bin/env bash
exec "\${JAVA_HOME:-$REA_TOOLS/jdk-21/Contents/Home}/bin/java" -jar "$REA_TOOLS/apktool-$ver/apktool.jar" "\$@"
EOF
  chmod +x "$REA_TOOLS/bin/apktool"
  echo "apktool: $ver -> $REA_TOOLS/bin/apktool"
}

install_jadx_mcp_jar() {
  local jar="$REA_TOOLS/android/jadx-headless-mcp-0.8.0-all.jar"
  local sha=4b9a01c23845c123c217840182d2b5f2c26a7ca20dec3d08810b310fc80a2372
  if [ -f "$jar" ]; then echo "jadx-mcp jar: already present"; return; fi
  say "jadx-headless-mcp 0.8.0 jar (pinned sha256)"
  mkdir -p "$REA_TOOLS/android"
  fetch https://github.com/1013503897/jadx-headless-mcp/releases/download/v0.8.0/jadx-headless-mcp-0.8.0-all.jar "$tmp/jadx-mcp.jar"
  verify "$sha" "$tmp/jadx-mcp.jar"
  mv "$tmp/jadx-mcp.jar" "$jar"
  echo "jadx-mcp jar: $jar"
}

install_rea() {
  local node_bin="$REA_TOOLS/node/bin"
  if [ -x "$node_bin/rea" ]; then
    echo "rea: $(PATH="$node_bin:$PATH" "$node_bin/rea" --version 2>/dev/null | head -n1) already installed"
  else
    say "rea-agents (npm global, inside the project-local Node)"
    PATH="$node_bin:$PATH" "$node_bin/npm" install --global --prefix "$REA_TOOLS/node" rea-agents
  fi
  PATH="$node_bin:$PATH" "$node_bin/rea" config --set REA_JADX_MCP_JAR="$REA_TOOLS/android/jadx-headless-mcp-0.8.0-all.jar" || true
  PATH="$node_bin:$PATH" "$node_bin/rea" config --set JAVA_HOME="$REA_TOOLS/jdk-21/Contents/Home" || true
}

install_cmdline_tools() {
  local dest="$ANDROID_HOME/cmdline-tools/latest"
  if [ -x "$dest/bin/sdkmanager" ]; then echo "android cmdline-tools: already installed"; return; fi
  say "Android command-line tools (into \$ANDROID_HOME, the layout sdkmanager expects)"
  fetch https://formulae.brew.sh/api/cask/android-commandlinetools.json "$tmp/clt.json"
  local url sha
  url="$(field "$tmp/clt.json" url)"
  sha="$(field "$tmp/clt.json" sha256)"
  fetch "$url" "$tmp/clt.zip"
  verify "$sha" "$tmp/clt.zip"
  unzip -q "$tmp/clt.zip" -d "$tmp/clt"
  [ -x "$tmp/clt/cmdline-tools/bin/sdkmanager" ] || { echo "cmdline-tools: unexpected archive layout" >&2; exit 1; }
  mkdir -p "$ANDROID_HOME/cmdline-tools"; rm -rf "$dest"
  mv "$tmp/clt/cmdline-tools" "$dest"
  echo "android cmdline-tools: $dest"
}

install_traffic() {
  say "mitmproxy and frida-tools (uv tools)"
  command -v mitmdump >/dev/null 2>&1 || uv tool install mitmproxy
  command -v frida >/dev/null 2>&1 || uv tool install frida-tools
}

[ $# -eq 0 ] && set -- core android
for part in "$@"; do
  case "$part" in
    core)
      install_node; install_jdk; install_jadx; install_apktool; install_jadx_mcp_jar; install_rea ;;
    android)
      install_cmdline_tools
      source scripts/env.sh
      scripts/emulator.sh create duo-root ;;
    traffic) install_traffic ;;
    *) echo "unknown part: $part (use core, android, traffic)" >&2; exit 1 ;;
  esac
done

uv sync --quiet
make hooks >/dev/null
echo
scripts/doctor.sh
cat <<'EOF'

Next:
  1. Review:   source scripts/env.sh && rea setup --client claude_code --dry-run
  2. Register: rea setup --client claude_code
  3. The mcp__rea__* tools load the next time Claude Code starts from a shell that ran
     `source scripts/env.sh`. Until then the rea CLI works as it is.
EOF
