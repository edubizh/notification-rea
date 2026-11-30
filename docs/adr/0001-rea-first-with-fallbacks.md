# ADR 0001: rea first, with named fallbacks

- Status: accepted (2026-11-30)

## Context
The project brief says to use rea (morluto/rea, rea-agents 7.0.0). rea covers several surfaces:
- Android APK static analysis (JADX), resources (apktool) and adb
- Frida
- Chrome over CDP, HAR captures, and JS bundle and route analysis

It also has gaps that affect this project directly:
- no live MITM proxy
- no arbitrary `adb shell` (so no `dumpsys notification`)
- no DEX string search
- no split-APK handling
- no service-worker capture
- no JS deobfuscation on macOS
- no iOS code analysis without decryption

## Decision
rea is the default tool on every surface it covers, and its Evidence ids are carried into our registry. Each gap has **one** pre-chosen fallback, listed in `docs/02-rea-playbook.md`:
- mitmproxy for live capture
- plain adb for the shell
- the jadx CLI with `rg` for string search
- DevTools for service workers

The kill rule is: two identical failures, then switch to the fallback.

## Consequences
We get rea's evidence discipline without stalling on its limits. Fallback output is registered as ordinary evidence, with `kind` set to the surface it covers.
