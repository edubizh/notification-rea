# Environment

Host: Eli's MacBook (Apple Silicon, macOS 15). Every tool is native arm64.

## One-time setup

```bash
make doctor            # read-only inventory; shows what is missing
make bootstrap         # asks before each install (node@24, temurin@21, jadx, apktool, adb, sdk tools,
                       # mitmproxy, frida-tools, the pinned JADX MCP jar, rea + Claude Code registration)
source scripts/env.sh  # REA_* timeouts, heap and paths; MCP_TOOL_TIMEOUT
# restart Claude Code from this shell so rea's MCP server inherits the environment
scripts/emulator.sh create
```

Known state on 2026-11-30, when this repo was created:
- Node was 24.6.0 from Homebrew, which is **too old for rea**. rea needs ≥ 24.22.1.
- There was no JDK, and none of adb, jadx, apktool, mitmproxy or frida was installed.
- Chrome, uv, Docker and Homebrew were present.

Upgrading Node also affects Eli's other projects. That is why bootstrap installs `node@24` and asks before doing it.

## Devices

| Device | Purpose | How |
|---|---|---|
| `duo-root` AVD (API 33, Google APIs image) | `adb root`, the system CA for mitmproxy, Frida, the clock runs (P5). GMS is present, so FCM push works. | `scripts/emulator.sh start duo-root`. Install the verified split APKs with `install_adb_package`, or with `adb install-multiple`. |
| `duo-play` AVD (API 35, Play image) | Realistic unrooted behavior with the real clock, online: onboarding, permission prompts, harvesting real sends. Create it only when a question needs it. | `scripts/emulator.sh start duo-play`. Install the same verified APKs with adb. There is no Play sign-in. |
| Chrome (CDP profile) | Web investigation | `scripts/chrome-cdp.sh`. The profile is at `~/.notification-rea/chrome-profile`, outside the repo. The chief drives it. |
| Test inbox | Email notifications (Q-052, Q-055) | A dedicated inbox for the project's test account. Its details stay in `workspace/accounts/`. |

There is no phone and no personal inbox in this project (ADR 0004).

## What Eli does

Only one thing: approve the install prompts for the toolchain. Everything else is the chief's.

The chief never handles Eli's credentials or personal accounts. It runs the app and the site logged out where they allow it. Where an account is needed, it creates a dedicated test account and keeps the details in `workspace/accounts/`, which is never committed (ADR 0004).

## Getting the APK

The Play Store needs a Google sign-in, so the APK comes from a public mirror. Use it only if the signing certificate matches a fingerprint that Duolingo publishes in `https://www.duolingo.com/.well-known/assetlinks.json`. Register the version, the hashes and the certificate check as evidence (Q-002). If the check fails, discard the file.

## Long runs and sleep

The MacBook sleeps when the lid is closed on battery. `caffeinate` cannot prevent that.
- Before any unattended run (the poller, a workflow, an emulator soak), check power and lid state yourself: `pmset -g batt`, and `ioreg -r -k AppleClamshellState -d 4 | grep AppleClamshellState`.
- If the Mac is not plugged in with the lid open, don't start the run. Tell Eli in one line and take another track.
- Nothing in the plan depends on an unattended multi-day run. Real sends are harvested when the emulators happen to be up (Q-055).

## Traffic capture

1. `scripts/mitm.sh <name>`. This listens on `:8080` and writes `workspace/traffic/<name>.raw.har`. When you stop it, it sanitizes the HAR automatically.
2. `scripts/emulator.sh install-ca` (once), then `scripts/emulator.sh proxy on`. Use the app. Then `proxy off`.
3. Give agents and rea **only the `.sanitized.har`**. Treat the raw HAR like a password.

If the app refuses connections through the proxy, it is pinning. Record that as evidence and go to ADR 0002. **Don't bypass it by default.**

## Paths

| Path | What | Committed? |
|---|---|---|
| `workspace/` | APKs, the jadx output tree, rea bundles, HARs, dumps, screenshots, recordings | **Never.** It is gitignored and the guard enforces that. |
| `evidence/index.yaml` | The registry of all evidence: metadata, hashes, short sanitized excerpts | yes |
| `findings/` | Deliverables | yes |
| `~/.notification-rea/` | The Chrome profile and any other session state | outside the repo |
