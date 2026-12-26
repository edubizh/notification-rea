# rea playbook for this investigation

This covers rea `rea-agents@7.0.0` (morluto/rea commit `87dcb53`, 2026-11-30), as far as this project needs it. File references like `rea:docs/...` point into that repo, so you can check any claim there.
If `rea --version` reports a newer major version, skim `rea:CHANGELOG.md` before relying on the tool names below.

**Rule zero:** rea is the first tool you reach for. It is not the only one. Each section ends with its known **gaps**. When rea can't do something, use the listed fallback right away. Never spend a slice trying to make rea do something it doesn't support.

---

## 1. Install, register, verify

Prerequisites (checked by `make doctor`):
- **Node ≥ 24.22.1** (or 22.x ≥ 22.23.4, or ≥ 26.12.1). rea never upgrades Node itself.
- **A full JDK 17+** that includes `jdk.compiler`. Use Temurin 21. A JRE will fail.
- **The JADX headless MCP jar**, pinned to `jadx-headless-mcp-0.8.0-all.jar`. Get its URL and checksum from `rea:docs/guides/android/android-analysis.md` around lines 155-200.
- **apktool ≥ 2.9.3.** Avoid versions below 2.9.2 and 3.0.0-3.0.1, which have CVEs.
- **adb** from Android platform-tools.
- **Optional:** `frida-tools` on the host, plus a matching `frida-server` on the rooted emulator.

Install and register:
```bash
npm install --global rea-agents          # global CLI: `rea`
rea setup --client claude_code --dry-run # review the plan
rea setup --client claude_code           # writes mcpServers.rea in ~/.claude.json + skill at ~/.claude/skills/reverse-engineer-anything
rea config --set REA_JADX_MCP_JAR=/abs/path/jadx-headless-mcp-0.8.0-all.jar
rea config --set JAVA_HOME="$(/usr/libexec/java_home -v 21)"
```
After this, **restart Claude Code**. The tools show up as `mcp__rea__<tool_name>`. They are deferred, so load them through ToolSearch, for example `select:mcp__rea__inspect_android_package`.

The following settings are read from the **environment that launches Claude Code**, not from `rea.json`:
```bash
export REA_JADX_OPERATION_TIMEOUT_MS=600000
export REA_JADX_HEAP_MIB=8192
export REA_ADB_PATH="$(command -v adb)"
export REA_APKTOOL_COMMAND="$(command -v apktool)"
export MCP_TOOL_TIMEOUT=900000            # Claude Code's own MCP call deadline
```
`scripts/env.sh` exports all of these. Run `source scripts/env.sh` before launching `claude`.

Readiness:
```bash
rea doctor --client claude_code --skill --json
rea doctor --provider jadx --json
rea inspect-adb-client
rea inspect-apktool-client
rea mcp doctor --json
```
- Inside a session, call `binary_session {}` and read `result.tool_availability`.
- `healthy:false` from doctor does not mean your workflow is broken. Check the specific provider you need.

Results larger than 32 KB are kept server-side. You get back a summary plus an exact `inspect_analysis_view` call to page through the rest. Page through it; don't re-run the producer.

If you see "timed out awaiting tools/call", that is Claude Code's deadline, not rea's. Don't repeat the unchanged call. Narrow it with a view or `detail:"summary"`, or raise `MCP_TOOL_TIMEOUT`.

## 2. Evidence: how rea results become our evidence

- Every rea producer returns an Evidence record with `evidence_id: ev_<64hex>`, `normalized_result`, digests, `limitations`, `coverage`, `unknowns` and `provenance`.
- A summary or view reply gets its own id. The full record is `normalized_result.parent_evidence_id`.
- **Retained records live only for the current MCP connection.** At the end of every phase slice:
  ```
  export_evidence_bundle {path: "/abs/.../workspace/rea-bundles/<phase>-<topic>-<yyyymmdd>.bundle.json"}
  ```
  In a later session, run `import_evidence_bundle {path}` to restore the ids. For the CLI, use `--evidence_output NEW_PATH` (it never overwrites) and `--evidence-bundle /abs/bundle.json`.
- Bundles hold raw app data, so they stay in `workspace/` and are never committed.
- To cite a rea result in our registry:
  ```
  uv run nrea evidence add --kind rea-output --source "rea <tool> ev_<id> in workspace/rea-bundles/<file>" --artifact workspace/rea-bundles/<file> ...
  ```
- rea keeps its own unknowns ledger (`record_unknown`, `update_unknown`). Mirror any unknown that matters into `findings/questions.yaml`. Ours is the canonical one.

## 3. Android static analysis (JADX via rea)

| Purpose | MCP tool | CLI |
|---|---|---|
| Manifest, components, permissions, intent filters | `inspect_android_package` | `rea inspect-android-package APK` |
| Full decoded manifest | `inspect_analysis_view {kind:"android",facet:"manifest",offset,limit}` | `rea inspect-analysis-view` |
| Find classes **by name** | `search_android_classes` (limit 256, `offset`) | `rea search-android-classes APK QUERY` |
| Class body and constants (`dex_static_value`) | `inspect_android_class` | `rea inspect-android-class APK CLASS` |
| Method body (Java, or smali fallback) | `inspect_android_method` | `rea inspect-android-method APK CLASS METHOD [--overload-index N]` |
| Who calls X, including **framework classes** | `trace_android_references` | `rea trace-android-references APK CLASS [--method-name M]` |
| App graph | `project_android_application_graph` | same |
| Signer, cert | `inspect_apk_signature` | |

**The highest-yield move for this project** is to trace call sites of framework APIs. It works even when the APK is obfuscated, because framework names survive R8:
- `android.app.NotificationManager` with `notify` and `createNotificationChannel`
- `androidx.core.app.NotificationManagerCompat` with `notify`
- `android.app.NotificationChannel` with `<init>`
- `androidx.core.app.NotificationCompat$Builder` with `build` and `setContentTitle`
- `android.app.AlarmManager` with `setExactAndAllowWhileIdle`, `setExact` and `set`
- `androidx.work.WorkManager` with `enqueue` and `enqueueUniquePeriodicWork`
- `androidx.core.app.ActivityCompat` with `requestPermissions`, `androidx.activity.result.ActivityResultLauncher` with `launch`, and `shouldShowRequestPermissionRationale`
- `com.google.firebase.messaging.FirebaseMessaging` with `getToken`

Each caller comes back with a `source_selector`. Pass that to `inspect_android_method`.

Limits:
- One JADX worker.
- The default deadline is 120 s. Set it to 600 s through `REA_JADX_OPERATION_TIMEOUT_MS`.
- There is a fixed 90 s upstream decompile limit for each method.
- The session is retired after 60 s idle, so the next call pays the cold-load cost again. Batch your calls.

**Gaps → fallbacks:**
- **No split-APK or AAB handling.** Analyze `base.apk` from the pulled split set. Resources can also live in config splits.
- **No DEX string or constant search.** For payload keys, channel ids and copy literals, run `jadx -d workspace/android/<ver>/jadx base.apk` once (output stays in workspace). Grep that tree with `rg`, then return to rea's `inspect_android_method` for the bodies you cite.
- **Overrides and reflection are unresolved.** `FirebaseMessagingService.onMessageReceived` won't show up as a reference. Start from the manifest service whose intent filter is `com.google.firebase.MESSAGING_EVENT`.
- **Obfuscated names.** Anchor on framework calls, string literals, resource ids and JSON keys. Don't anchor on class names.

## 4. Android resources (apktool via rea)

```
decode_android_resources {path: base.apk, detail:"summary",
  view:{kind:"android-resources", facet:"strings", name_prefixes:["notification","reminder","streak","push","practice"]}}
```
- Discover the real prefixes first, with one broad page of the strings facet.
- Limits: 2000 strings per page, 10000 in total, 600 s decode.
- Smali is skipped. Every call decodes fresh, so export the bundle.
- With `--detail summary` or `--view`, the CLI needs `--evidence_output`.

## 5. Android device (adb via rea)

**Read-only tools:**
- `list_adb_devices`, `inspect_adb_device`, `list_adb_processes`, `inspect_adb_window`
- `read_adb_logcat {pid, count≤10000, buffer}` (a dump, not a stream)
- `resolve_adb_packages`, `inspect_adb_package`
- `pull_adb_package {output_directory: <new dir>}`, which pulls **the whole split set**
- `capture_adb_screen`, `collect_adb_bugreport`

**Tools that change the device:**
- `install_adb_package`, `start_adb_app`, `stop_adb_app`
- `start_adb_activity`, which takes an action, a data URI, a component and typed extras. It is good for firing deep links.

**Gaps → plain `adb shell`:** rea has **no arbitrary shell**. Use adb directly for:
- `dumpsys notification --noredact` (`scripts/notif-poller.sh`)
- `dumpsys alarm`, `dumpsys jobscheduler`, `cmd notification`
- `pm grant|revoke com.duolingo android.permission.POST_NOTIFICATIONS`
- `appops`
- `date` and `settings put global auto_time 0`, for the clock experiments (use `scripts/emulator.sh clock +<n>[h|d]`, which sets the clock by Unix time)
- `input`

Three traps found on the `duo-root` image (API 33) on 2026-11-30:
- `adb shell` re-joins its arguments, so quote the whole device command once more: `adb shell "cmd notification post -t 'a title' a_tag 'a body'"`.
- While adb runs as root, `cmd notification post` fails silently. Run `adb unroot` first, or `scripts/emulator.sh clock reset`, which does it.
- `cmd notification cancel` does not exist on API 33.

## 6. Frida via rea (optional, rooted emulator only)

- Tools:
  - `list_frida_devices`, `list_frida_processes`
  - `start_frida_session {mode:"attach", device_id, pid}`
  - `load_frida_script {source_kind:"file", path:"/abs/scripts/frida/<hook>.js"}`
  - `frida_session_status {detail:"summary"}`, `close_frida_session`
  - `instrument_with_frida`, for one bounded run of at most 60 s
- rea **does not start frida-server**. Start it yourself with `adb shell`.
- Use attach-by-PID. Spawning by package name is unverified.
- Android Frida is unverified in rea's own CI. If it misbehaves twice, switch to the standalone `frida` CLI.
- Useful hooks:
  - `NotificationManager.notify` (args: id, tag, Notification extras, channel)
  - `FirebaseMessagingService.onMessageReceived`, to dump `RemoteMessage.getData()`
  - `AlarmManager.set*` and the WorkManager enqueue calls, to see schedules
  - `ActivityResultLauncher.launch`, for permission asks
- **Policy:** these hooks only *observe* our own app instance. There is no TLS-pinning bypass (the ADR 0002 default stands).

Found on 2026-12-02 with frida 17.30.0 and Duolingo 6.106.7 (EV-0120):
- **Gap: attach-by-PID misses a push.** A push usually wakes a new process, and it handles the message before anything can attach. Fallback: `scripts/frida/observe-spawn.py`, which holds each new process of the app at its start (spawn gating), loads `scripts/frida/notify-observe.js` and lets it go. Run it with the Python of the frida-tools install: `"$(uv tool dir)/frida-tools/bin/python" scripts/frida/observe-spawn.py com.duolingo workspace/<dir>/frida-events.jsonl`.
- **Frida 17 gives a script loaded through its API no `Java` object.** Only the `frida` CLI still has it built in. The runner bundles `frida-java-bridge` itself; its build folder `workspace/tools/frida-agent` needs `npm install frida-java-bridge` once.
- **frida-server** must have the version of `frida --version`, for `android-arm64`. It is at `workspace/tools/frida-server-<version>/`. After each boot: `adb push … /data/local/tmp/frida-server`, then `adb shell "su 0 chmod 755 /data/local/tmp/frida-server && su 0 /data/local/tmp/frida-server -D"`. `su 0` avoids `adb root`, which restarts adbd and breaks `cmd notification post`.
- **Firebase's and WorkManager's own names are obfuscated** in this build (`handleIntent` and `onMessageReceived` are `a`, `b` and `c`; `androidx.work.WorkManager` is not found). Hook what cannot be renamed: `com.google.firebase.iid.FirebaseInstanceIdReceiver.onReceive`, the `RemoteMessage(Bundle)` constructor, `android.app.JobSchedulerImpl.schedule`, and the framework classes.
- **Never `am force-stop` a test install.** It puts the app in Android's stopped state, which blocks pushes and clears its alarms and jobs until it is opened again. To test a fresh process, `am kill` drops a cached one the way Android does under memory pressure.

## 7. Web (Chrome over CDP via rea)

1. Start Chrome with a dedicated profile, using `scripts/chrome-cdp.sh`. Chrome 136+ ignores the debug port on the default profile. The chief drives that window: logged out first, then on a project test account (ADR 0004).
2. The endpoint must be exactly `http://127.0.0.1:9222`.

| Purpose | Tool |
|---|---|
| Tabs | `list_browser_targets` |
| Passive page capture: network with **initiator stacks**, scripts, JSON shapes, storage keys | `inspect_web_page {include_script_sources, include_json_body_shapes, include_storage_keys, include_console_text, observation_ms: 60000, allowed_origins:[...]}` |
| Static chunk graph, endpoints, routes, source maps | `analyze_web_bundle {fetch_source_maps:true, detail:"summary", view:{kind:"web-bundle",collection:"endpoints"}}` |
| Timeline while a human acts | `observe_web_session`. Wait for the armed event before acting. |
| Which functions ran during an action | `observe_web_execution`. Doesn't cover service workers. |
| Listeners on a button | `inspect_web_event_listeners {selector}` |
| Export scripts for static analysis | `export_web_scripts` → `analyze_javascript_application` → `trace_application_feature {seed}` |
| Map a minified position to its source | `trace_web_source_location` |
| Repeatable scripted flow | `capture_browser_scenario`. Use connect mode, `environment.service_workers:"allow"`, and `capture.network:{request_body:true,response_body:true,header_values:true}`. |

Seeds for `trace_application_feature`:
- `Notification.requestPermission`, `pushManager`, `subscribe`, `applicationServerKey`, `serviceWorker.register`
- `firebase`, `messaging`, `getToken`
- `reminder`, `notify`, `push`, `email`
- the settings endpoint paths you observed

**Gaps → fallbacks:**
- **Passive capture returns no bodies, header values or cookies,** only value-free JSON shapes. To see bodies, save a DevTools HAR, or use a scenario with body capture. Sanitize the HAR right away with `nrea sanitize-har`.
- **Scope defaults to the page origin.** Add the API and CDN origins to `allowed_origins`. Read `completeness.excluded` before you claim something is absent.
- **Service workers are not captured.** Save the SW script from DevTools (Application → Service Workers) into `workspace/web/sw/`, then run `analyze_javascript_application` on it. Use `chrome://serviceworker-internals` and `chrome://gcm-internals` for push-subscription facts.
- **No permission pre-grant in launch mode.** Do permission flows by hand in connect mode.
- **No JS deobfuscation on macOS,** because Wakaru is Linux-only. Use source maps if Duolingo ships them. If not, read the code minified.

## 8. Saved network captures (HAR) via rea

```
inspect_web_network_capture {capture_path:"/abs/workspace/traffic/x.sanitized.har", format:"har", detail:"summary"}
inspect_analysis_view {kind:"api-surface", include_query_parameter_names:true, include_request_header_names:true}
compare_static_and_observed_endpoints {application:<JS evidence>, capture:<HAR evidence>, origin:"https://www.duolingo.com"}
```
- HAR 1.2 only. Inputs are capped at 32 MiB; raise the cap per call with `max_input_bytes`.
- **rea refuses a whole HAR for one body that declares base64 and is not.** Its message: `invalid_request` at `/response/content/text`, "HAR content declares base64 but its text is not valid canonical base64". Until 2026-12-26 `nrea sanitize-har` wrote such bodies (a placeholder beside the encoding mark); a file sanitized since then loads as written (EV-0362, Q-094). For a file sanitized before, sanitize the raw capture again into a new file, and leave the old one where entries name it.
- rea doesn't handle native `.mitm` files on macOS. Export HAR from mitmproxy instead.
- **rea has no live MITM proxy.** mitmproxy is the capture tool (see `docs/03-environment.md`).

## 9. iOS

There is no practical code analysis without a decrypted binary, and App Store builds are FairPlay-encrypted. We do **not** decrypt or jailbreak.
- What still works through rea: plist, entitlement and resource inspection of an IPA you already have (`open_bundle_resources`, `inspect_plist`, `inspect_signature`).
- Everything else on iOS is black-box observation. See P6 in `docs/01-plan.md`.

## 10. Constraints from rea's own disclaimer

Quoted from `rea:DISCLAIMER.md`:
- It does not support "circumventing DRM … or other technical protection measures; … tampering with online services; bypassing authentication, bot protection or access controls"
- "Authorization to inspect an artifact does not necessarily authorize execution, interception, device changes, or interaction with another party's system."

Our own rules are in `docs/05-scope-and-ethics.md`.
