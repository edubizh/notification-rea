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
| `duo-play` AVD (API 35, Play image) | Acquire the app from Google Play. Observe realistic unrooted behavior, onboarding and permission prompts. | `scripts/emulator.sh start duo-play`. Eli signs in to Play and installs Duolingo. |
| `duo-root` AVD (API 33, Google APIs image) | `adb root`, the system CA for mitmproxy, Frida, clock experiments. GMS is present, so FCM push works. | `scripts/emulator.sh start duo-root`. Install the split APKs pulled from `duo-play` with `install_adb_package`, or with `adb install-multiple`. |
| Eli's own phone | P5 longitudinal (14+ days), and iOS observation if it's an iPhone | Manual diary and screenshots. See `findings/longitudinal/README.md`. |
| Chrome (CDP profile) | Web investigation | `scripts/chrome-cdp.sh`. The profile is at `~/.notification-rea/chrome-profile`, outside the repo. |
| Eli's email inbox | Email notifications (P5) | Ingest only with Eli's go-ahead. Copy each email's subject, time and body text into the diary, after redacting it. |

## Human steps ("Waiting on Eli")

The AI must never enter credentials, create accounts or accept terms on Eli's behalf. Instead, it lists these steps in `STATUS.md`:
1. Approve the bootstrap installs.
2. Sign in to Google Play on `duo-play` and install Duolingo.
3. Log in to Duolingo on `duo-play` and in the CDP Chrome profile, using an account Eli owns. For the onboarding flows (P4), Eli creates a **fresh** test account himself.
4. Start the P5 protocol on his phone and keep the diary.
5. Decide on ADR 0002 if the app pins certificates.

## Long runs and sleep

The MacBook sleeps when the lid is closed on battery. `caffeinate` cannot prevent that.
- Before any unattended run (the poller, a workflow, an emulator soak), check that the Mac is plugged in with the lid open. If it isn't, ask.
- P5 runs on the phone for exactly this reason.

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
