# Source before launching `claude` so rea's MCP server inherits these:  source scripts/env.sh
# (rea reads these from the server environment, not from ~/.config/rea/rea.json)
#
# The toolchain is project-local (scripts/bootstrap.sh). Sourcing this file changes PATH for the
# current shell only. It never touches Homebrew's Node or the shell profile.
export REA_TOOLS="${REA_TOOLS:-$HOME/.local/share/rea}"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"

# JDK: the project-local Temurin 21 first, then any system JDK 21.
if [ -x "$REA_TOOLS/jdk-21/Contents/Home/bin/javac" ]; then
  export JAVA_HOME="$REA_TOOLS/jdk-21/Contents/Home"
elif /usr/libexec/java_home -v 21 >/dev/null 2>&1; then
  export JAVA_HOME="$(/usr/libexec/java_home -v 21)"
fi

# PATH, most specific first. Each entry is added once, however often this file is sourced.
_nrea_path() { case ":$PATH:" in *":$1:"*) ;; *) [ -d "$1" ] && PATH="$1:$PATH" ;; esac; return 0; }
_nrea_path "$HOME/.local/bin"                      # uv tools: mitmproxy, frida-tools
_nrea_path "$ANDROID_HOME/cmdline-tools/latest/bin"
_nrea_path "$ANDROID_HOME/platform-tools"
_nrea_path "$ANDROID_HOME/emulator"
[ -n "${JAVA_HOME:-}" ] && _nrea_path "$JAVA_HOME/bin"
_nrea_path "$REA_TOOLS/bin"                        # jadx, apktool
_nrea_path "$REA_TOOLS/node/bin"                   # node 24 LTS, npm, rea
unset -f _nrea_path
export PATH

export REA_JADX_MCP_JAR="${REA_JADX_MCP_JAR:-$REA_TOOLS/android/jadx-headless-mcp-0.8.0-all.jar}"
export REA_JADX_OPERATION_TIMEOUT_MS="${REA_JADX_OPERATION_TIMEOUT_MS:-600000}"
export REA_JADX_HEAP_MIB="${REA_JADX_HEAP_MIB:-8192}"
command -v adb >/dev/null 2>&1 && export REA_ADB_PATH="$(command -v adb)"
command -v apktool >/dev/null 2>&1 && export REA_APKTOOL_COMMAND="$(command -v apktool)"
export MCP_TOOL_TIMEOUT="${MCP_TOOL_TIMEOUT:-900000}"
