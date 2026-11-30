# Scope and ethics

This is personal research and education. The aim is to understand how a well-known product designs notifications for retention. We observe and analyze the software on devices and accounts that Eli owns.
- Duolingo's Terms of Service apply.
- rea's own `DISCLAIMER.md` applies. In particular: authorization to inspect a file does not, by itself, authorize interception or interaction with someone else's service.

## In scope

- Static analysis of the app as distributed. This means the APK pulled from our own device, and the web bundle as served to our own browser.
- Observing our own app instances: the notifications we receive, the screens we see, and the traffic that our own device sends and receives.
- Observe-only instrumentation, such as Frida hooks that log calls, on our own emulator.
- Reading public material: papers, blogs, talks, patents, help pages, store listings.
- Changing our own device's clock, permissions and settings.

## Out of scope (hard rules)

- **Never touch other users or their data.** No enumeration, and no requests for other users' profiles beyond what the app does on its own.
- **No load and no automation against Duolingo servers.** Don't replay or fuzz API calls, don't scrape, and don't run scripted loops. Normal app use generates the traffic we study.
- **No bypassing of paywalls, Super/Max features, ads or DRM. No account manipulation.**
- **No bypassing of TLS pinning, root detection or integrity checks** unless Eli has explicitly decided to allow it in ADR 0002. Even then, it is allowed only on our own emulator and only to observe.
- **No iOS decryption or jailbreak.**
- **No redistribution.** Binaries, decompiled code, bulk resources and Duolingo assets never go in this public repo (`docs/04-evidence-standard.md`).
- **No credentials handled by the AI.** Eli logs in himself.
- **No outreach.** Never contact Duolingo, its staff or anyone else about this project.

If a step looks like it is drifting toward any of the above, stop. Record it in STATUS → "Waiting on Eli" and continue on another track.
