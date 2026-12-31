# Environment

Host: Eli's MacBook (Apple Silicon, macOS 15). Every tool is native arm64.

## One-time setup

```bash
make doctor                      # read-only inventory; shows what is missing
scripts/bootstrap.sh             # = core android. Project-local: no brew, no sudo, no shell-profile edit
scripts/bootstrap.sh traffic     # mitmproxy and frida-tools, when P4 needs them
source scripts/env.sh            # puts the project toolchain on PATH for this shell; REA_* and MCP_TOOL_TIMEOUT
rea setup --client claude_code --dry-run   # review, then run it again with --yes
# start Claude Code from this shell, so that rea, adb and jadx are on PATH and the MCP tools load
```

**The toolchain is project-local on purpose.** Homebrew's Node (24.6.0 on this Mac) is too old for rea, which needs ≥ 24.22.1, and upgrading it would affect Eli's other projects. So `scripts/bootstrap.sh` leaves Homebrew alone:

| What | Where | Installed on 2026-11-30 |
|---|---|---|
| Node 24 LTS, npm, `rea` | `~/.local/share/rea/node` | Node 24.23.0, rea-agents 7.0.0 |
| Temurin JDK 21 | `~/.local/share/rea/jdk-21` | 21.0.13 |
| jadx, apktool | `~/.local/share/rea/bin` | jadx 1.5.7, apktool 3.0.3 |
| JADX MCP jar (pinned sha256) | `~/.local/share/rea/android` | 0.8.0 |
| Android command-line tools, platform-tools, emulator, the `duo-root` image | `~/Library/Android/sdk` | API 33 Google APIs arm64 (8.2 GB) |

Every download is checked against a sha256 from its publisher, GitHub or Homebrew's metadata. To remove everything, delete those two directories, `~/.android/avd/duo-root.*`, and the `rea` entry in `~/.claude.json` (a backup from before the change is at `~/.claude.json.rea.backup`).

`rea setup` registers the MCP server with absolute paths to the project-local Node, so the registration does not depend on PATH. The registration is global: the `rea` server and its skill are visible in every Claude Code project on this Mac.

## Devices

| Device | Purpose | How |
|---|---|---|
| `duo-root` AVD (API 33, Google APIs image) | `adb root`, the system CA for mitmproxy, Frida, the clock runs (P5). GMS is present, so FCM push works. | `scripts/emulator.sh start duo-root`. Install the verified split APKs with `install_adb_package`, or with `adb install-multiple`. |
| `duo-root2` AVD (the same image as `duo-root`) | A second rooted phone with a device identity and a Firebase registration of its own, for a fresh install while the install on `duo-root` must stay as it is. Made on 2026-12-25 for the sign-up walk under the proxy (Q-040, Q-041). **Never up together with `duo-root`** (16 GB of memory). | `scripts/emulator.sh create duo-root2` downloads nothing when the image is on disk. `EMU_HOLD_NET=1 scripts/emulator.sh start duo-root2`; then every command that addresses a device takes the AVD's name from `EMU_AVD`: `EMU_AVD=duo-root2 scripts/emulator.sh ca-mount`, `proxy on`, `net on`. frida-server is pushed once from `workspace/tools/frida-server-17.30.0/`. It boots without `-writable-system`: the CA goes in by `ca-mount`, in memory. |
| `duo-play` AVD (API 35, Play image) | Realistic unrooted behavior with the real clock, online: onboarding, permission prompts, harvesting real sends. Create it only when a question needs it. | `scripts/emulator.sh start duo-play`. Install the same verified APKs with adb. There is no Play sign-in. |
| Chrome (CDP profile) | Web investigation | `scripts/chrome-cdp.sh`. The profile is at `~/.notification-rea/chrome-profile`, outside the repo. The chief drives it. |
| Test inbox | Email notifications (Q-052, Q-055) | A dedicated inbox for the project's test account. Its details stay in `workspace/accounts/`. |

There is no phone and no personal inbox in this project (ADR 0004).

## The harvest rig (Q-043, Q-055)

To catch a real push on `duo-root`, online and on the real clock. The Mac must be on AC power with the lid open. Start each of the three long commands as its own background task, from the repo root:

```bash
scripts/emulator.sh start duo-root
adb push workspace/tools/frida-server-"$(frida --version)"/frida-server /data/local/tmp/frida-server
adb shell "su 0 chmod 755 /data/local/tmp/frida-server && su 0 /data/local/tmp/frida-server -D"
"$(uv tool dir)/frida-tools/bin/python" scripts/frida/observe-spawn.py com.duolingo workspace/<dir>/frida-events.jsonl
scripts/notif-poller.sh emulator-5554 300
scripts/harvest-watch.sh emulator-5554 workspace/<dir>/watch 16
```

- `harvest-watch.sh` ends with code 0 when the app posts a notification, 2 at its deadline, 3 when the battery guard powered the emulator off, 4 when adb lost the device, 5 when the disk guard powered it off (under 400 MB free on the emulator's disk; `HARVEST_MIN_DISK_MB`). Its `watch.log` notes clock skew and any gap in which the Mac slept.
- Since the first push was read (2026-12-03, 20:01), `harvest-rig.sh` starts the watcher with `HARVEST_KEEP_GOING=1`: it no longer ends at a notification. It saves a dump and notes a line whenever the app's posted notifications change, and keeps its guards up. `HARVEST_KEEP_GOING=0` brings back the stop at the first one.
- `frida-events.jsonl` holds raw payloads. It stays in `workspace/`. Read it with `scripts/harvest-events.py [--from <line>] [--payload]`: a timeline of deliveries (with the time the server sent each), posts, icon changes and alarms, with the trial user's id and the device id replaced. Reading it with an ad-hoc `grep` prints those ids. Besides deliveries, channels, posts, alarms and jobs, the hooks log the launcher alias the app enables (`component`, the home-screen icon) and the intent inside every PendingIntent the app creates (`pending-intent`), which is what a tap on a notification or on one of its buttons would open.
- **After any time offline, boot with the network held back:** `EMU_HOLD_NET=1 scripts/emulator.sh start duo-root`, then frida-server and the rig, then `scripts/emulator.sh net on`. Firebase keeps what was sent to a phone that was offline and may hand it over within seconds of the reconnect, so the hooks have to be attached first. `start` then drops everything the phone sends from the first seconds of the boot (adbd answers before Android's network stack is up), switches to airplane mode once Android is up, and removes the block; `net on` turns airplane mode off, the way a phone joins the network.
- **Run the three tasks detached, with `scripts/harvest-rig.sh`** (since 2026-12-02, 17:44). Started as background tasks of a session, they die within a minute or two of a `/clear`, a compaction into a new session or the session's end, and the battery and disk guards with them. Detached, they outlive all three:

  ```bash
  scripts/harvest-rig.sh start workspace/<dir> 36   # the same three tasks, with nohup and pid files
  scripts/harvest-rig.sh status                     # processes, last writes, pushes seen, clock, power
  scripts/harvest-rig.sh stop                       # the emulator stays up
  ```

  `status` ends with code 1 when a task is down or adb cannot reach the device. A new session only needs `status`: the run's folder is kept in `workspace/harvest-current`. Since 2026-12-03 it starts a fourth task, a recorder of the phone's whole logcat (`logcat-full.txt`): the watcher's own log is filtered and ends with the watcher, at the first notification.
- **The emulator can end by itself, and nothing starts it again.** On 2026-12-02 at 23:24 its process ended without a line in its log, while the Mac was on battery and busy with another program. The watcher then ends with code 4 and `status` says the device is not reachable. To bring the watch back: the held-back boot above, frida-server, `harvest-rig.sh start` in a new folder, `net on`.
- When the hooks are stopped while attached, the next attach to the same process can time out (seen once, 17:44 on 2026-12-02). `adb shell am kill com.duolingo` lets Android drop the idle process, and its next start comes up under the spawn gate with the hooks on.
- **A closed lid still pauses everything,** on AC power too. Only Eli can change that, with `sudo pmset -a disablesleep 1` while plugged in (and `0` to undo). `status` shows whether it is set.
- **The clock.** After the Mac has slept, the emulator's clock runs behind. Set it with `adb shell su 0 date @$(date +%s)` and turn automatic time off until the next boot (`adb shell settings put global auto_time 0`): on 2026-12-02 the phone went back to the lagging time by itself three and a half hours after it had been set by hand, and stayed there for seven minutes. The watcher notes a skew of more than 5 seconds, but not its end.
- **The zone.** `scripts/emulator.sh start` sets the Mac's zone and turns Android's automatic zone off. With it on, the phone changed to GMT at about 19:07 on 2026-12-02, in the middle of a watch. The emulator tells the phone the Mac's zone by name, in a form that Android reads wrongly when the zone's id has three parts, and Android then takes GMT; the first such signal after a boot is applied, and later ones only when the phone's time and zone detection starts over. The app passed GMT on to Duolingo's server within hours, without being opened (`findings/android/README.md`), so a wrong zone on the test phone moves what the server sends. Check `adb shell getprop persist.sys.timezone` whenever the rig's `status` is read.
- To stop: `scripts/harvest-rig.sh stop`, then `adb shell reboot -p` for a clean power-off. Do not open the app, and never `am force-stop` it.
- The phone drops a `practice` push meant for another day and a `streak_saver` before 20:00 (`findings/android/README.md`), so a push that Firebase delivers late may never show. The emulator has to be online when the server sends.

### A short reconnect, step by step

One read of Firebase's queue takes about 25 minutes, 15 of them online. The reads of 2026-12-09, 12-12 and 12-15 went this way (`workspace/android/6.106.7-2508/q083-reconnect-20261215/watch/watch-log-to-0314.txt`). It is the first device step of its session, with the Mac on AC power and quiet.

1. Check power and the disk (a snapshot costs about 2.3 GiB). `EMU_HOLD_NET=1 scripts/emulator.sh start duo-root`. A cold boot takes the Mac's clock. The emulator itself refuses to start on a short disk: on 2026-12-16, with 1.4 GiB free, version 37.3.10 ended with "FATAL | Your device does not have enough disk space to run avd" in `workspace/emulator-duo-root.log`, before it touched the AVD, and the start script then waits for a device that never comes (stop it by its pid); with 4.5 GiB free it booted. Where its limit lies between the two was not measured; Android's own troubleshooting page (section "Check for adequate disk space", read on 2026-12-26 by a fetch agent) says the emulator "doesn't start unless at least 5 GB is free", and our one start with about 4.5 GiB lies at that figure. So plan for 5 GiB free, read that log ten seconds after a start, and free room first: the code trees under `workspace/android/<version>/` (`jadx`, `q045-smali/apktool`) can be rebuilt, and each folder's `REMOVED-<date>.txt` has the command. Since 2026-12-26 both rebuilt trees and the public dataset's raw folder are gone, each with such a note, and nothing else in `workspace/` is known to be rebuildable.
2. Prove which state is live before any network: the write times of the app's own files (`stat` as root, names masked) against the last power-off and the last snapshot. The boot itself rewrites some files.
3. `adb shell "su 0 /data/local/tmp/frida-server -D"`, then `scripts/harvest-rig.sh start workspace/android/6.106.7-2508/<new folder> 2`. Check that `processes hooked` is above 0, and the clock and zone lines. `scripts/clock-run.sh dump <folder> baseline-offline`.
4. Write the expectation into `watch/watch.log`, each branch whole and with its count of messages, in a command of its own. A minute later, `scripts/emulator.sh net on`.
5. Stay 15 minutes and open nothing. Read with `scripts/harvest-events.py --payload`, the app's own lines (`grep 'Growth - Notifications'` through the id mask) and Android's event log.
6. `scripts/emulator.sh net off`, a dump, a snapshot in airplane mode if the disk allows, `scripts/harvest-rig.sh stop`, `adb shell reboot -p`. If the read left an alarm of the app pending and no snapshot was saved, leave the phone up, offline, until the alarm has fired.
7. Make the masked copy of the log again at the end, freeze the watch log's lines for the evidence entry, and have a checker register what the record says.

`duo-root` as first booted on 2026-11-30 [observed: EV-0032]: Android 13 (API 33), a userdebug build, arm64 only, 1080x2400 at 420 dpi, Google Play services 23.18.18 present, `adb root` works, cold boot in about 21 seconds. Nothing seen would stop Firebase Cloud Messaging, but no app has received a push on it yet. `scripts/emulator.sh start` sets the device to the Mac's timezone (or to `EMU_TZ`) and turns the automatic zone off, because the image otherwise runs on GMT ("The zone", above). A snapshot named `p0-clean` holds the state before any app was installed.

## What Eli does

Only one thing: approve the install prompts for the toolchain. Everything else is the chief's.

The chief never handles Eli's credentials or personal accounts. It runs the app and the site logged out where they allow it. Where an account is needed, it creates a dedicated test account and keeps the details in `workspace/accounts/`, which is never committed (ADR 0004).

## Getting the APK

How the APK is obtained is Eli's decision (ADR 0004). The chief does not download it from a mirror: the harness refused that as unauthorized access on 2026-11-30.

Whatever the source:
- Use the file only if its signing certificate matches a fingerprint that Duolingo publishes in `https://www.duolingo.com/.well-known/assetlinks.json`.
- Register the version, the hashes and the certificate check as evidence (Q-002).
- Discard the file if the check fails.

`apksigner` is not installed. So the cryptographic check is the install itself: Android installs a split set only when its signatures verify.

On 2026-12-01 Eli downloaded the Play split set of 6.106.7 (2508) from APKMirror, and it passed both checks (EV-0062, EV-0063). The files are in `workspace/android/6.106.7-2508/`.

## Clock runs (Q-042, Q-050)

Days in minutes, on `duo-root`, offline and from a snapshot. The protocol and what the pilot found are in `findings/longitudinal/README.md`, Part 1. The order that worked on 2026-12-06:

```bash
EMU_HOLD_NET=1 scripts/emulator.sh start duo-root        # boots in airplane mode
adb emu avd snapshot load q055-day1-offline              # the device takes the snapshot's clock
scripts/clock-run.sh guard                               # packet block, automatic time off, then the offline check
adb shell 'su 0 kill $(pidof frida-server); su 0 /data/local/tmp/frida-server -D'   # the snapshot's own one holds a dead session
"$(uv tool dir)/frida-tools/bin/python" scripts/frida/observe-spawn.py com.duolingo <run>/frida-events.jsonl   # background
adb logcat -v threadtime -b main,system,events,crash -T 1 > <run>/logcat-full.txt                              # background
scripts/clock-run.sh dump <run> baseline
scripts/clock-run.sh step <run> <label> '2026-12-04 01:59:31'    # one alarm per hop; 30 s to settle is enough
scripts/clock-run.sh next <run>                                  # or let the stepper find the stop: one hop
scripts/clock-run.sh until <run> '2026-12-09 00:00:00' 12        # hops in a row, 12 at most, each checked offline
adb emu avd snapshot load q055-day4-offline              # the live install back, before any network
adb shell reboot -p                                      # a cold boot takes the Mac's clock again
```

- `<run>` is a folder under `workspace/longitudinal/clock-runs/`. Every dump is a numbered folder in it.
- `step` refuses to move the clock unless airplane mode is on, the packet block is in place, a ping fails and automatic time is off. A snapshot load brings back the snapshot's settings, automatic time among them, so run `guard` after every load.
- Hop to the END of an inexact alarm's window (`origWhen` plus `window` in the dump, plus a second). Inside the window Android holds the alarm for up to an hour of real time.
- `step` drops the app's cached process first (`am kill`), so that the time change starts a new one and WorkManager sets its jobs against the new clock.
- `next` reads the app's alarms and WorkManager's waiting work from the device and hops to the earliest stop: one second past the end of an alarm's window, or past a job's due time. So a job keeps its own hour: the pilot's last hop crossed 04:00 and ran the stale-push job at 22:00, and `next` stops at 04:00 first. Five housekeeping workers are no stop (`HOUSEKEEPING` in `src/nrea/clockrun.py`); a worker that is not on that list is one, so a worker nobody has seen yet gets its own hop. An alarm that counts time since boot is named as out of a hop's reach. Exit 5 means nothing is ahead.
- `until` repeats `next` while the next stop lies before the given time, up to its limit of hops. Run it for about five days a call and read each call's output before the next.
- `next` and `until` print each dump in five lines: alarms, waiting work, the shade, the launcher alias (`uv run nrea clock-brief <dump folder>`; `scripts/clock-run.sh summary <dump folder>` prints all of one). `uv run nrea clock-next <dump folder>` names the stop for any dump on disk. On the pilot's fourteen dumps it names the hops the pilot chose by hand.
- Every dump holds `screen.png`, a screenshot of whatever the phone shows. Leave the home screen with the widget open before a run.
- A load takes about seven seconds, and three days took eleven hops and 14 minutes. With `until`, 30 days took 41 hops and 17 minutes (2026-12-07): about 25 seconds a hop on an idle Mac, and up to minutes a hop while other work loads it.
- Android's hourly widget update counts time since boot and does not run with the hops, so the streak widget is rebuilt only at the icon's checks. Where the card matters, give the update by hand after a hop, still offline: `adb shell "su 0 am broadcast -a android.appwidget.action.APPWIDGET_UPDATE -n com.duolingo/com.duolingo.streak.streakWidget.StreakWidgetProvider --eia appWidgetIds <id>"` (the id is in `dumpsys appwidget`).
- The launcher's second page holds the widget: after any home key, swipe to it again before the next dump (`adb shell input swipe 900 1200 200 1200 200`).
- Run an `until` of more than about ten hops with `run_in_background`, and pipe it through `tee` only: a `cut` or `grep` between the stepper and `tee` holds the log back until the end.
- The first `guard` right after a load can be refused ("the packet block is missing"): run it again, in a loop of a few tries. It passed within seconds each time (2026-12-08).
- No lesson starts offline on our installs ("Go online to take this lesson", EV-0148). A clock run holds days without a lesson only. An active day, and anything that shows at a lesson's end, needs an install that is online on the real clock.
- A snapshot saved in airplane mode keeps its own clock at a load. One saved online (`q040-decline`) takes the Mac's clock within the same second, and about 19 seconds later Android delivers every alarm that fell due in between, all at once (EV-0150). To run such a snapshot from its own minute, send one root command right after the load, in this order, and only then `guard` (EV-0151):

  ```bash
  adb emu avd snapshot load q040-decline
  adb shell "su 0 sh -c 'settings put global auto_time 0; settings put global auto_time_zone 0; cmd connectivity airplane-mode enable; date @1796198166'"   # 02:56:06 on 2026-12-02
  ```

  Airplane mode comes before the clock, so the clock is never a wrong one while a network is there. Check with `dumpsys alarm` that the sign-up's six alarms still wait. This snapshot is older than the hooks: push `workspace/tools/frida-server-17.30.0/frida-server` to `/data/local/tmp/` again. Turning the emulated radio off first (`adb emu gsm voice off`) does not keep the clock.
- For about half a second at each such load the no install is online. A caution, not a finding: both installs are the same phone and the same package, and whether Firebase would hand the yes install's waiting pushes to the no install was not looked up. So do not leave the no install online while the yes install has a queue that is still to be read (Q-058). At the first load of 2026-12-08 Play services logged that it could not connect; the other two loads were not logged in their first second.
- To read what the app has saved at a stop (the streak, the day summaries, the saved user, its datastore records, its last-active record): `scripts/saved-fields.sh <run> <label>`. It pulls those files into the run's private `appdata/`, lists their write times on the device clock, and prints single fields with every id masked (`uv run nrea saved-fields <folder> [--all]`). The app's own streak, with the freezes it has applied, is not in those files: it is in the device's log at each widget request (`grep 'Widget SDUI Request'` in the masked log; EV-0254).
- Android kills the app's idle process at a clock move even when the stepper is told to keep it (`CLOCK_RUN_KEEP_PROCESS=1`): the time change starts many other processes, and the empty one goes (EV-0245). An alarm of the app then starts a new process.
- To open the app in a run, resolve the launcher entry first, because the icon's alias changes: `adb shell cmd package resolve-activity --brief -c android.intent.category.LAUNCHER com.duolingo`, then `am start -n` with that name. `uiautomator dump` gives the screen's text and bounds; one tap per call.

## Our own push payloads (Q-046, ADR 0005)

Offline only, on `duo-root`, delivered by the chief and never by an agent. The order that worked on 2026-12-09:

```bash
EMU_HOLD_NET=1 scripts/emulator.sh start duo-root
export NREA_UID_FILE=workspace/accounts/duo-root-yes-install.uid   # for payloads that write @UID@
scripts/push-sweep.sh q055-day4-offline <run> <spec file> 12        # load, guard, hooks, baseline, every kind and variant
scripts/clock-run.sh deliver <run> <label> <spec or payload file> [kind] [variant] [settle]   # one payload by hand
adb emu avd snapshot load q055-day4-offline                         # the live install back, before any network
```

- `deliver` sends one root `am broadcast` to the app's own Firebase receiver with the extras a real delivery carries (EV-0199), after the same four-part offline check as a clock move, and then takes a dump. The script it pushes to the device refuses by itself outside airplane mode. Nothing goes through Firebase or any server.
- **Use a snapshot in which the Duolingo process is alive.** A process that the delivery itself starts never finishes the handler's state load without a network: nothing is shown, and every later delivery waits behind it (EV-0238). `q055-day4-offline` holds a process that was online 13 minutes before the snapshot. `push-sweep.sh` refuses a snapshot without one. When a follow-up alarm should fire in that process, keep it through the hop: `CLOCK_RUN_KEEP_PROCESS=1 scripts/clock-run.sh next <run>`.
- A spec file is a YAML list of entries with `type`, `payload` (the data map, every value a string) and optional `variants` (each a `change` of keys; `null` removes a key). `uv run nrea push-kinds <file>` lists them, `uv run nrea push-script` prints the device script for one. A variant that sets no `notification_id` gets its own, because the phone shows nothing for a push that repeats the last id.
- The kinds we received are the base of the first payloads: `scripts/harvest-events.py <events> --export KIND OUT.json [--nth N] --our-words` writes one delivery's data map to a private file with our placeholder words; `--uid-file` saves the install's user id for `@UID@`.
- `<run>/deliveries.tsv` lists each delivery: dump folder, kind, variant, the device's clock, and the line of `<run>/frida-events.jsonl` after which its events begin (`scripts/harvest-events.py <events> --from N --jobs`).
- The device's log prints the test user's id (the app's own log lines). Read `logcat-masked.txt`, which `push-sweep.sh` writes, never `logcat-full.txt`; mask any ad-hoc read with `sed -E 's/[0-9]{15}/<uid>/g'`.
- The app's own log names what it does with a follow-up: `grep 'Growth - Notifications' logcat-masked.txt` ("Scheduled ONE_HOUR follow-up", "Skipping follow-up notification with stale streak freeze data", "Re-pinging user").
- A payload's `num_streak_freezes` has to match the phone's count, or the phone skips its own one-hour copy as stale (EV-0239).

## Web push and the test inbox (Q-084)

**Nothing may take the screen.** Eli works on the Mac while a session runs. A project browser starts in the background and hidden, every tab opens with `background: true`, and no tool raises a window (`Page.bringToFront`, `Target.activateTarget`). `scripts/webpush-chrome.sh start` does the first and warns when the frontmost app changed; check with `lsappinfo front`. Do not leave a browser with a window running after a session: it can put notifications on his screen. The one browser that outlives a session is the headless watch below (`scripts/webpush-rig.sh`).

**The profiles** (all under `workspace/web/`, private):

| Profile | Test user | State on 2026-12-24 |
|---|---|---|
| `chrome-profile-onb1-20261130` | trial user of 2026-11-30, no lesson finished | subscribed since 12-09, site allowed, last version Chrome 159; Chrome's log is switched on at each held start, last on 12-24 |
| `chrome-profile-q024b-20261209` | trial user of 2026-12-09, no lesson finished | the same |
| `chrome-profile-q084e-20261213` | the test account with an email address (`workspace/accounts/q084-duolingo.json`), one lesson finished on 12-13 | subscribed since 12-13 through Chrome's own dialog, site allowed, the rest as the first row |

**A stored push is handed over once.** By Chrome's code a push that arrives while the site is not allowed is dropped and the subscription deleted, and Chrome connects to the push service at start. So a profile that holds a subscription goes online only like this:

```bash
scripts/webpush-chrome.sh start <profile> <port> held         # no network: a proxy nobody listens on
node scripts/webpush-watch.mjs record <port>                  # Chrome's own log of push events, for three days
node scripts/webpush-watch.mjs allow <port> https://www.duolingo.com   # only if `setting` does not read allow
scripts/webpush-chrome.sh stop <port>                         # it saves its files; check the Preferences file
node scripts/webpush-watch.mjs watch <port> <outdir> &        # waits for the browser, then follows it
scripts/webpush-chrome.sh start <profile> <port>              # online: what the push service kept arrives in seconds
scripts/webpush-events.py <outdir>/raw.jsonl --payload        # the only way to read it: ids replaced
scripts/webpush-chrome.sh stop <port>                         # never in the first minutes: a push that arrives at a quit is lost
```

- The tab is `about:blank`. No page of the site is opened, so the test user makes no visit.
- Chrome's log keeps each push's decrypted payload and each notification's title and body, also with no tool attached. Nothing in the browser keeps the sender's send time: a push read later has only the time it arrived.
- A push sent with lifetime 0 while the browser is closed never arrives. Only a browser that is online at the send hour sees those.
- The whole order was rehearsed on a scratch profile with pushes of our own to a page of our own (`workspace/web/q084/rehearsal/`). Rehearse again after a Chrome update. **Last rehearsed on 2026-12-24 at Chrome 159.0.8154.113, headless** (`workspace/web/q084/rehearsal-20261224/NOTES.md`): the order held, and the three profiles went through it that night. Check `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --version` against that number before the next read.
- On the online start the launcher's guard prints its line about a second after a stored push has been shown (the rehearsal of 12-24: 1.2 s). For a stored push only the held start's guard speaks beforehand, so never skip the held start.
- `workspace/web/q084/chief-held-leg.sh <profile-name> <port> <outdir>` runs the held part of the order for one profile, headless, and writes its record; it exits 1 if the guard or the setting does not read as it must.

**A browser that is online at a send hour is headless.** A push sent with a short lifetime is seen only by a browser that is online when it is sent, and the worker shows every push as a notification. So that nothing reaches the screen, add `headless` to both starts of the order above:

```bash
scripts/webpush-chrome.sh start <profile> <port> held headless   # no window, no Dock icon; stops by itself if macOS would show its notifications
scripts/webpush-chrome.sh start <profile> <port> headless        # the same, online: stay through the send hour, then read and stop as above
node scripts/webpush-watch.mjs banners <port>                    # the guard by hand: exit 0 only if Chrome keeps notifications in its own message center
```

- Headless alone is not enough. By Chrome's code the macOS notification path has no headless branch, and a plain headless start read as using the system's notification center; with the features `NativeNotifications` and `SystemNotifications` off it read as not using it (EV-0284). The launcher turns both off and checks before it leaves the browser running.
- Rehearsed on the scratch profile with pushes of our own on 2026-12-14: one sent with a lifetime of 60 seconds, one with 0, and one stored while the browser was closed were all recorded, each with its payload (EV-0284; `workspace/web/q084/headless/`). Not rehearsed: Duolingo's own worker, and a notification that asks to stay on screen.
- No check we have can see a banner: the terminal has no screen capture. That none shows rests on Chrome's own histogram and on its code.
- Headless denies a new permission request without a prompt, so the profile must already hold the site as allowed.
- Any start of Chrome can wake its updater. After a Chrome update, rehearse again before a read.

**A watch through the send hours belongs to no session.** A read that needs a session to start at a given hour fails: twice a kickoff came hours before anything was due. So the browsers stay online by themselves, headless and detached, and any later session reads what they recorded:

```bash
scripts/webpush-rig.sh start <run-dir> <profile>:<port> [<profile>:<port> ...]   # after each profile's held start, above
scripts/webpush-rig.sh status                                 # first, every session while a watch runs
scripts/webpush-events.py <run-dir>/<profile>/raw.jsonl --payload   # what one browser received, ids replaced
node scripts/webpush-watch.mjs gcm <port>                     # is the push connection up, and for which sites
scripts/webpush-rig.sh stop                                   # asks each browser to quit
```

- The rig refuses a profile whose own file does not hold the site as allowed. The held start (the setting, Chrome's log) is still done by hand first, one profile at a time.
- Each browser has its own watcher, started before it. A heartbeat writes one line a minute (the clock, the power source, the lid, whether each browser answers) and every tenth minute the state of each push connection.
- **A watcher ends when its browser closes the connection, and the heartbeat starts it again.** All three ended in one millisecond when the Mac entered a dark-wake state on AC power (2026-12-14, 17:07:33 EST), and nothing brought them back for 65 minutes. Since 18:38 EST that day the heartbeat starts a watcher again within a minute while its browser answers and writes `watcher restarted` into the run's `rig.log`; `status` lists those lines. Chrome reads its stored log of push events back to the new watcher, so a push is kept. What a service worker requested between the end and the restart is not recorded. Rehearsed with the scratch profile, outside the rig and with no network (`workspace/web/q084/mend-rehearsal/`): a watcher ended by hand was running again 42 seconds later, with the stored log read back. Not rehearsed: a sleep of the Mac.
- **A gap between two heartbeat lines is a time the Mac slept.** On battery the Mac sleeps after a minute without use, lid open or not (seen on 2026-12-14: asleep for most of 11:09 to 15:10, by `pmset -g log`). `status` lists the gaps. A push with a short lifetime that was sent in a gap is lost, so "nothing was sent" can be said only for the minutes between gaps.
- The rig holds the Mac awake on AC power, and on battery until `NREA_RIG_HOLD_UNTIL` (a local hour of the start's day, default 23:45) while the battery is above `NREA_RIG_BATTERY_FLOOR` percent (default 40). A closed lid on battery still pauses everything.
- **Start it with `NREA_RIG_BATTERY_FLOOR=101` unless one evening is worth the battery:** the hold is then on AC power only, and on battery the browsers are online while the Mac is awake by itself. On 2026-12-14 the default hold, with a session's agents running, took the battery from 88% at 19:27 to 12% at 23:31 EST, and the rig was stopped for it. The run started at 00:03 EST on 2026-12-15 has the floor at 101. A send hour that falls into a sleep is then a queue read at the next wake: the payload names its send time, so what arrives late bounds the lifetime from below, and what does not arrive parts nothing ("not sent" or "expired").
- A closed lid ends the watchers like a doze does (20:43:28 EST on 2026-12-14; EV-0301). That evening a waiter the chief had left running started them again in a dark wake two minutes later, and the heartbeat wrote no restart all evening. **On 2026-12-15 the heartbeat's restart ran on the live watch for the first time, twice:** the watchers ended at 00:16:00 EST (the lid closed for four seconds, on AC power) and at 00:29:20 (an idle dark wake on AC power, in spite of the hold), and were running again 10 and 52 seconds later (`workspace/web/q084/read-20261215/`: `rig-log-to-0034.txt`, `watcher-starts-0034.txt` and the power log beside them; not registered as evidence yet). So on AC power the hold keeps the Mac out of full sleep, not out of the dark-wake state; the rig's processes run in that state. On 2026-12-30 one push was received, and its worker ran, while the power log showed a dark wake on AC power and no full wake, one case (EV-0382; changed on 2026-12-31, Q-099: this said whether a push is received in that state is not shown yet). On 12-14 the Mac then slept, with short dark wakes, to 21:07:34: read `pmset -g log` for the state, never the heartbeat's `lid=` field, which said `open` through that sleep (EV-0297).
- This is the one case in which a browser of the project outlives a session. It is headless, and the launcher's guard has stopped it if macOS would show its notifications.
- **A restart of the Mac ends the watch, and nothing starts it again.** The run of 2026-12-15 ended that way on 12-17 and the board said "a watch runs" for a week. At the first kickoff after any gap, run `last reboot` and `scripts/webpush-rig.sh status` before believing the board; `make status` names the last run's folder whether or not it runs. The heartbeat can also end by itself while the browsers go on (it wrote its last line at 20:51:21 EST on 12-16, the watchers theirs at 23:20:45; why was not found), and then nothing restarts a watcher. After any end the profiles go online again only by the held start.
- A watcher's own file tells when the Mac dozed: each `browser-gone` line seen beside a saved power log falls on the second of a "Sleep" or "Entering DarkWake" line. Read the `ts` and `kind` keys only; everything else in `raw.jsonl` goes through `scripts/webpush-events.py`.

**Chrome's own permission dialog** cannot be seen in a page screenshot, and the terminal has no screen-capture permission. Start Chrome with `--enable-ui-devtools=<port> --enable-features=ui-debug-tools-enable-synthetic-events` and read the bubble with `workspace/web/q084/rehearsal/uidev.mjs <port> sub PermissionPromptBubbleBaseView`; `press PermissionPromptBubbleBaseView Allow` presses its button. That is a press through Chrome's interface port, not a person's click.

**The test inbox** is a throwaway mailbox at [mail.tm](https://mail.tm), a public service with a documented API (ADR 0004: a test account never uses Eli's address). `scripts/inbox.py pull` saves every new message with its raw source under `workspace/mail/q084/` and prints one masked line for each. **The service keeps a message for 7 days only, so run `pull` at the start of every session.** The mailbox's details are in `workspace/accounts/q084-inbox.json`; there is no password reset. `scripts/inbox.py show N` prints a saved mail's text part through the mask, and `show N --html` its HTML part as text with each image by its alt text and file name (the weekly mail has no text part). The mask replaces the mailbox's address, the account's name and any value a mail carries between two left-to-right marks that is not a plain count. Before a masked view is saved or quoted, run `python3 workspace/audit/tools/chief-mailcheck.py <outdir>`: it writes the views only if none of the account's secret forms is in them. On 2026-12-25 the mailbox's domain was no longer on the service's list, and the list itself was empty; the mailbox still read as live (`workspace/audit/tools/chief-mailstate.py` prints dates and flags only). Whether it still takes in mail is not known: a pull that finds a new mail would show it.

## Long runs and sleep

The MacBook sleeps when the lid is closed on battery. `caffeinate` cannot prevent that.
- Before any unattended run (the poller, a workflow, an emulator soak), check power and lid state yourself: `pmset -g batt`, and `ioreg -r -k AppleClamshellState -d 4 | grep AppleClamshellState`.
- If the Mac is not plugged in with the lid open, don't start the run. Tell Eli in one line and take another track.
- Nothing in the plan depends on an unattended multi-day run. Real sends are harvested when the emulators happen to be up (Q-055).

## Traffic capture

The order that worked on 2026-12-25 (Q-005, on the yes install's reconnect; the run's log is `workspace/android/6.106.7-2508/q087-reconnect-20261225/watch/watch.log`):

1. Boot with the network held and attach the hooks ("A short reconnect", steps 1 to 3). **Name the install's zone at the start** (`EMU_TZ=<zone> EMU_HOLD_NET=1 scripts/emulator.sh start duo-root`) whenever the Mac's zone is not the install's: the start script gives the phone the Mac's zone. On 12-25 the Mac was in another zone than on 12-16; the first boot ran in it for a minute, offline, and four of the tracker's events carried its name to the server later.
2. `scripts/emulator.sh ca-mount`: the proxy's CA over the system store as a tmpfs. Nothing is written to the system image and nothing reboots. A reboot or a snapshot load takes it away, and a snapshot saved after it holds it. Its last lines must show the tmpfs in the mount namespace of the app's process and of Play services. `install-ca` (the system image rewritten, two reboots) was not needed on API 33 and has not been run.
3. `scripts/mitm.sh start <name>`, then `scripts/emulator.sh proxy on`, both before the network comes on. The proxy runs detached, listens on the Mac's loopback only, opens the TLS of Duolingo's hosts only and passes every other connection through, so Play services and Firebase's own connection are not touched.
4. Use the phone. `scripts/mitm.sh hosts <name>` shows at any moment which hosts were asked for and how each handshake ended. A `client-failed` line on a Duolingo host is what pinning looks like from the proxy: then `proxy off`, record the refusal as evidence and go to ADR 0002. **Don't bypass it.**
5. `scripts/emulator.sh net off`, `scripts/emulator.sh proxy off`, then `MITM_LITERALS="$(cat workspace/accounts/<the install's uid file>) $(cat workspace/accounts/<its username file>)" scripts/mitm.sh stop <name>`, which writes the HAR and sanitizes it. Give it both values, in a command of its own: a stop without them sanitizes without them.
6. Give agents and rea **only the `.sanitized.har`** and the `.tls.jsonl` (host names and handshake outcomes). Treat the raw HAR and the proxy's own log like a password.

**What the sanitizer leaves in a body** (Q-094, fixed on 2026-12-26; checked on the third walk's capture, EV-0362):

- A body that the capture holds as base64 is dropped: its text is empty, the encoding mark is gone and a comment says so. On the walk's capture that was 143 videos and one byte stream, and rea read the file as the tool wrote it. No copy with emptied bodies is needed any more.
- A string that is itself a JSON object or array, as each inner answer of a `/batch` call is, is sanitized as JSON and written back as a string. The user's id is a quoted placeholder there, and a key that marks a secret is redacted inside it as outside.
- A boolean is kept under any key. Every other value under a key whose name holds one of the parts in `SENSITIVE_KEY_PARTS` is redacted, an object or a list as a whole. The test is a substring, so it takes more than secrets: `phone` matches the microphone keys, `auth` matches `authorId`, `session` matches `num_sessions_completed`. Read such a value from the raw file through a script that prints the one field, never by loosening the list.
- A key of an object goes through the same replacement as a value, so a map keyed by the user's id does not carry the id out.
- After every capture, hold the result against its raw file with the private helper `workspace/audit/tools/chief-harcheck.py RAW SANITIZED <uid file> <username file>`: it prints counts only, among them how often each private value still occurs plain, URL-encoded or in base64, which must be 0. It parses the raw file whole. On 2026-12-26 the free disk fell from over 3 GiB to 527 MiB within seven minutes in which a raw file of 275 MB was parsed four times (three runs of the helper, one of the sanitizer) beside a test run and an agent; we read that as swap (3 GiB of swap files stood at the end; their size before was not taken). Run it once, with nothing else heavy beside it, and read `df` after.

**A fresh install under the proxy** (Q-040 and Q-041, 2026-12-25, on `duo-root2`; the run's log is `workspace/android/6.106.7-2508/q040-walk3-20261225/watch/watch.log`). The same order, with `EMU_AVD=duo-root2` in front of `ca-mount`, `proxy` and `net`, and with these differences: install the split set while the network is still held and do not launch it; run `ca-mount` a second time with `EMU_CA_CHECK` naming a process started after the first, because the app has no process yet whose namespace could be shown (a Settings process started after the mount had the tmpfs); and after `net on` wait until Play services is connected to Firebase (`dumpsys activity service com.google.android.gms/.gcm.GcmService`, the line `connected=`; it took about a minute on a phone that had never been online) before the app's first launch, as a phone in use would be.

Read an install's queue before another state of the same phone goes online. A state without that install logs in to Firebase as the same device, and may be handed the queue or report the app as gone. That is our reading of how Firebase treats one device, and it was not tested.

## Paths

| Path | What | Committed? |
|---|---|---|
| `workspace/` | APKs, the jadx output tree, rea bundles, HARs, dumps, screenshots, recordings | **Never.** It is gitignored and the guard enforces that. |
| `evidence/index.yaml`, `evidence/part-*.yaml` | The registry of all evidence: metadata, hashes, short sanitized excerpts. New entries go to `index.yaml`; past 256 KiB its oldest entries move to a closed part named for their ids (`uv run nrea evidence rotate`, and by itself at every `add`), so no file nears the guard's 512 KiB. Read it with `nrea.registry.entries`, never one file alone | yes |
| `findings/` | Deliverables | yes |
| `~/.notification-rea/` | The Chrome profile and any other session state | outside the repo |
