# Source before launching `claude` so rea's MCP server inherits these:  source scripts/env.sh
# (rea reads these from the server environment, not from ~/.config/rea/rea.json)
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$PATH"
export REA_JADX_MCP_JAR="${REA_JADX_MCP_JAR:-$HOME/.local/share/rea/android/jadx-headless-mcp-0.8.0-all.jar}"
export REA_JADX_OPERATION_TIMEOUT_MS="${REA_JADX_OPERATION_TIMEOUT_MS:-600000}"
export REA_JADX_HEAP_MIB="${REA_JADX_HEAP_MIB:-8192}"
command -v adb >/dev/null && export REA_ADB_PATH="$(command -v adb)"
command -v apktool >/dev/null && export REA_APKTOOL_COMMAND="$(command -v apktool)"
/usr/libexec/java_home -v 21 >/dev/null 2>&1 && export JAVA_HOME="$(/usr/libexec/java_home -v 21)"
export MCP_TOOL_TIMEOUT="${MCP_TOOL_TIMEOUT:-900000}"
