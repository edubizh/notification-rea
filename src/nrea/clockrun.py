"""Where an offline clock run stops next (Q-050).

``scripts/clock-run.sh`` moves the emulator's clock in hops. The pilot (Q-042, EV-0136) chose each
hop by hand from the dump before it. This module reads the same dump and names the next stop:

* a wall-clock alarm of the app fires on a hop only when the hop passes the END of its window, so
  its stop is one second after ``origWhen`` plus ``window``;
* a WorkManager job runs by itself after a hop past its due time, at the hop's hour, so a job gets
  a stop of its own, one second after it is due;
* an alarm that counts time since boot does not move with the clock, and no hop reaches it.

The earliest stop wins, and a hop never crosses a second one. Work on the housekeeping list is not
a stop; a worker that is not on the list is, so one nobody has seen yet gets its own hop.

Limit: a job's due time is read as local time with the UTC offset the device had at the dump. A
job due on the far side of a daylight-saving change would be an hour off.
"""

from __future__ import annotations

import calendar
import re
import time
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path

from nrea import notiflog

PKG = "com.duolingo"

# Workers that say nothing about notifications and would cost a hop each time (EV-0136): two
# clean-ups that wait for an idle phone, an upload that waits for a network, an hourly fetch of
# calendar events and a twelve-hourly upload of contact hints.
HOUSEKEEPING: tuple[str, ...] = (
    "OldFilesCleanupWorker",
    "SessionResourcesCleanupWorker",
    "LearnerSpeechUploadWorker",
    "CalendarEventOTAWorker",
    "RecommendationHintsUploadWorker",
)

WALL_CLOCK = ("RTC_WAKEUP", "RTC")
ENQUEUED = 0  # WorkManager's state for work that waits

_NOW = re.compile(r"nowRTC=(\d+)=(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)")
_ALARM = re.compile(
    r"Alarm\{\w+ type \d+ origWhen (\d+) whenElapsed \d+ (\S+)\}\s*\n"
    r"\s+tag=(\S+)\s*\n"
    r"\s+type=(\w+) origWhen=.*? window=(\S+)"
)
_DURATION = re.compile(r"(\d+)(ms|d|h|m|s)")
_UNIT = {"d": 86400, "h": 3600, "m": 60, "s": 1, "ms": 0}
_LOCAL = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True)
class Alarm:
    tag: str  # the last part of the action, e.g. UNEXTENDED_STREAK_APP_ICON_UPDATE
    kind: str  # RTC_WAKEUP, RTC, ELAPSED_WAKEUP or ELAPSED
    when: int  # epoch seconds for a wall-clock alarm, seconds since boot for the others
    window: int  # seconds


@dataclass(frozen=True)
class Work:
    job: str  # the JobScheduler id
    worker: str  # the worker class without its package
    state: int
    due: int  # epoch seconds


@dataclass(frozen=True)
class Schedule:
    now: int  # the device's clock at the dump, epoch seconds
    utc_offset: int  # seconds east of UTC
    alarms: tuple[Alarm, ...]
    work: tuple[Work, ...]

    def local(self, epoch: int, fmt: str = _LOCAL) -> str:
        return time.strftime(fmt, time.gmtime(epoch + self.utc_offset))


@dataclass(frozen=True)
class Stop:
    at: int  # the epoch second to set the clock to
    label: str  # for the dump folder: MMDD-HHMM-<what>
    reason: str


def duration_seconds(text: str) -> int:
    """Android's ``+1h0m0s0ms`` in whole seconds."""
    return sum(int(number) * _UNIT[unit] for number, unit in _DURATION.findall(text))


def _epoch(local: str) -> int:
    return calendar.timegm(time.strptime(local, _LOCAL))


def _last_part(name: str) -> str:
    return re.split(r"[./:]", name)[-1]


def read_schedule(alarm_text: str, work_text: str, pkg: str = PKG) -> Schedule:
    """The app's alarms and waiting work, from ``alarm.txt`` and ``work.txt`` of one dump."""
    clock = _NOW.search(alarm_text)
    if clock is None:
        raise ValueError("no nowRTC line: this is not the text of `dumpsys alarm`")
    now = int(clock[1]) // 1000
    utc_offset = _epoch(clock[2]) - now
    alarms = [
        Alarm(_last_part(tag), kind, int(when) // 1000, duration_seconds(window))
        for when, owner, tag, kind, window in _ALARM.findall(alarm_text)
        if owner == pkg
    ]
    work = []
    for line in work_text.splitlines():
        fields = [field.strip() for field in line.split(" | ")]
        try:
            job, worker, state, due = fields[0], fields[1], int(fields[2]), _epoch(fields[6])
        except (IndexError, ValueError):
            continue  # not a row: sqlite's own message, or an empty line
        work.append(Work(job, _last_part(worker), state, due - utc_offset))
    return Schedule(now, utc_offset, tuple(dict.fromkeys(alarms)), tuple(work))


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def read_folder(folder: Path, pkg: str = PKG) -> Schedule:
    """The schedule of one dump folder of ``scripts/clock-run.sh``."""
    return read_schedule(_text(folder / "alarm.txt"), _text(folder / "work.txt"), pkg)


def _enabled_components(package_text: str) -> list[str]:
    names, inside = [], False
    for line in package_text.splitlines():
        if line.strip() == "enabledComponents:":
            inside = True
        elif inside and re.fullmatch(r"\s+[a-z]\w*(\.\w+)+", line):
            names.append(line.strip())
        else:
            inside = False
    return names


def brief(folder: Path, pkg: str = PKG) -> list[str]:
    """One dump in five lines: the device's time, then the app's alarms, work, shade and icon."""
    schedule = read_folder(folder, pkg)
    stamp = "%m-%d %H:%M:%S"
    when = _text(folder / "when.txt").splitlines()
    device = when[1].removeprefix("device: ").split(" (")[0] if len(when) > 1 else ""
    alarms = [
        f"{a.tag} {schedule.local(a.when, stamp)} +{a.window // 60} min"
        if a.kind in WALL_CLOCK
        else f"{a.tag} (since boot)"
        for a in schedule.alarms
    ]
    waiting = [w for w in schedule.work if w.state == ENQUEUED]
    named = [
        f"{w.worker} due {schedule.local(w.due, stamp)}"
        for w in waiting
        if w.worker not in HOUSEKEEPING
    ]
    work = ["; ".join(named)] if named else []
    if len(waiting) > len(named):
        work.append(f"(+{len(waiting) - len(named)} housekeeping)")
    shade = [
        f"{n.tag}/{n.id} " + (f'"{n.title}"' if n.title else "(no title)") + f" on {n.channel}"
        for n in notiflog.parse_dump(_text(folder / "notif.txt"), pkg)
    ]
    icon = [
        name.rsplit(".", 1)[-1]
        for name in _enabled_components(_text(folder / "package.txt"))
        if "Launcher" in name
    ]
    return [
        f"== {folder.name}: device {device or schedule.local(schedule.now)}",
        f"   alarms: {'; '.join(alarms) or '(none)'}",
        f"   work: {' '.join(work) or '(none)'}",
        f"   shade: {'; '.join(shade) or '(empty)'}",
        f"   icon: {', '.join(icon) or '(default)'}",
    ]


def out_of_reach(schedule: Schedule) -> list[Alarm]:
    """The app's alarms that count time since boot, which a move of the clock does not move."""
    return [alarm for alarm in schedule.alarms if alarm.kind not in WALL_CLOCK]


def next_stop(schedule: Schedule, ignore: Collection[str] = HOUSEKEEPING) -> Stop | None:
    """The earliest moment ahead at which an alarm's window has ended or a job has come due."""
    ahead: list[tuple[int, str, str]] = []
    for alarm in schedule.alarms:
        if alarm.kind in WALL_CLOCK:
            end = alarm.when + alarm.window
            window = f"window {alarm.window // 60} min, ends {schedule.local(end)}"
            reason = f"alarm {alarm.tag}, set for {schedule.local(alarm.when)}, {window}"
            ahead.append((end, alarm.tag.replace("_", "-"), reason))
    for item in schedule.work:
        if item.state == ENQUEUED and item.worker not in ignore:
            reason = f"job {item.job} {item.worker}, due {schedule.local(item.due)}"
            ahead.append((item.due, item.worker, reason))
    # What is due this second or earlier runs by itself, or is held by something a hop cannot give.
    ahead = [entry for entry in ahead if entry[0] > schedule.now]
    if not ahead:
        return None
    first = min(entry[0] for entry in ahead)
    here = [entry for entry in ahead if entry[0] == first]
    more = f"+{len(here) - 1}" if len(here) > 1 else ""
    label = f"{schedule.local(first + 1, '%m%d-%H%M')}-{here[0][1].lower()}{more}"
    return Stop(first + 1, label, "; ".join(entry[2] for entry in here))
