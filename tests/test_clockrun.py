"""Where an offline clock run stops next (Q-050): read from the stepper's own dumps.

The alarm text below is cut from a dump of the pilot (2026-12-06, 01:45:01 on the device), with one
alarm of another app left in. The work rows are the stepper's read of WorkManager's table.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from nrea import clockrun
from nrea.cli import main

from .conftest import FIXTURES

NOW = 1796539501  # 2026-12-06 01:45:01 EST
ICON_AT = 1796608830  # 2026-12-06 21:00:30 EST

HEAD = "  nowRTC=1796539501153=2026-12-06 01:45:01.153 nowELAPSED=10612890\n"
OTHER_APP = """\
    RTC_WAKEUP #26: Alarm{1242eda type 0 origWhen 1796540000000 whenElapsed 11111737 com.other.app}
      tag=*walarm*:com.other.app/.Receiver
      type=RTC_WAKEUP origWhen=2026-12-06 01:53:20.000 window=0 repeatInterval=0 count=0 flags=0x1
"""


def alarm(
    tag: str, *, when_ms: int = ICON_AT * 1000, window: str = "+1h0m0s0ms", kind: str = "RTC_WAKEUP"
) -> str:
    number = {"RTC_WAKEUP": 0, "RTC": 1, "ELAPSED_WAKEUP": 2, "ELAPSED": 3}[kind]
    return (
        f"    {kind} #27: Alarm{{59ec805 type {number} origWhen {when_ms} whenElapsed 79941737"
        " com.duolingo}\n"
        f"      tag=*walarm*:com.duolingo.action.{tag}\n"
        f"      type={kind} origWhen=2026-12-06 21:00:30.000 window={window} repeatInterval=0"
        " count=0 flags=0x20\n"
        "      whenElapsed=+19h15m28s847ms maxWhenElapsed=+20h15m28s847ms\n"
    )


def work(worker: str, due: str, *, job: str = "163", state: int = 0) -> str:
    return f"{job} | {worker} | {state} | 0 | 86400 | 2026-12-05 04:00:12 | {due} | 0 | SomeName\n"


STALE = work("feature.notifications.ExpireStalePushesWorker", "2026-12-06 04:00:12")
CALENDAR = work("core.calendar.event.CalendarEventOTAWorker", "2026-12-06 02:44:32", job="209")


def stop(alarms: str = "", rows: str = "") -> clockrun.Stop | None:
    return clockrun.next_stop(clockrun.read_schedule(HEAD + OTHER_APP + alarms, rows))


def test_the_dump_gives_the_devices_clock_and_only_the_apps_alarms() -> None:
    schedule = clockrun.read_schedule(HEAD + OTHER_APP + alarm("LOST_STREAK_APP_ICON_UPDATE"), "")
    assert schedule.now == NOW
    assert schedule.utc_offset == -5 * 3600
    assert [(a.tag, a.kind, a.when, a.window) for a in schedule.alarms] == [
        ("LOST_STREAK_APP_ICON_UPDATE", "RTC_WAKEUP", ICON_AT, 3600)
    ]


def test_an_inexact_alarm_is_reached_one_second_past_its_windows_end() -> None:
    found = stop(alarm("UNEXTENDED_STREAK_APP_ICON_UPDATE"))
    assert found is not None
    assert found.at == ICON_AT + 3600 + 1
    assert "UNEXTENDED_STREAK_APP_ICON_UPDATE" in found.reason
    assert found.label == "1206-2200-unextended-streak-app-icon-update"


def test_an_exact_alarm_is_reached_one_second_past_its_time() -> None:
    found = stop(alarm("STREAK_ALARM", window="0"))
    assert found is not None and found.at == ICON_AT + 1


def test_alarms_that_end_in_the_same_second_are_one_stop() -> None:
    found = stop(
        alarm("LOST_STREAK_APP_ICON_UPDATE") + alarm("UNEXTENDED_STREAK_APP_ICON_UPDATE"),
    )
    assert found is not None and found.at == ICON_AT + 3601
    assert "LOST_STREAK_APP_ICON_UPDATE" in found.reason
    assert "UNEXTENDED_STREAK_APP_ICON_UPDATE" in found.reason
    assert found.label == "1206-2200-lost-streak-app-icon-update+1"


def test_the_earlier_of_two_alarms_is_the_stop_and_the_later_one_is_not_crossed() -> None:
    early = (ICON_AT - 7200) * 1000
    found = stop(alarm("FLAKY", when_ms=early) + alarm("UNEXTENDED_STREAK_APP_ICON_UPDATE"))
    assert found is not None and found.at == ICON_AT - 7200 + 3601
    assert "UNEXTENDED" not in found.reason


def test_a_job_due_before_the_alarms_window_ends_is_the_stop() -> None:
    found = stop(alarm("UNEXTENDED_STREAK_APP_ICON_UPDATE"), STALE)
    assert found is not None
    assert found.at == NOW + (2 * 3600 + 15 * 60 + 11) + 1  # 04:00:13 on the device
    assert "ExpireStalePushesWorker" in found.reason
    assert found.label == "1206-0400-expirestalepushesworker"


def test_housekeeping_work_is_not_a_stop() -> None:
    found = stop(alarm("UNEXTENDED_STREAK_APP_ICON_UPDATE"), CALENDAR)
    assert found is not None and found.at == ICON_AT + 3601
    assert stop(rows=CALENDAR) is None


def test_a_worker_nobody_listed_gets_its_own_stop() -> None:
    found = stop(rows=CALENDAR + work("streak.SomeNewWorker", "2026-12-06 02:00:00", job="300"))
    assert found is not None and "SomeNewWorker" in found.reason


def test_the_ignore_list_can_be_replaced() -> None:
    schedule = clockrun.read_schedule(HEAD, CALENDAR)
    found = clockrun.next_stop(schedule, ignore=())
    assert found is not None and "CalendarEventOTAWorker" in found.reason


@pytest.mark.parametrize(
    "row",
    [
        work("streak.SomeNewWorker", "2026-12-06 01:45:01"),  # due this second: it runs by itself
        work("streak.SomeNewWorker", "2026-12-05 04:00:00"),  # overdue, held by a constraint
        work("streak.SomeNewWorker", "2026-12-06 04:00:00", state=1),  # running
        "Error: unable to open database file\n",  # the read of the table failed
    ],
)
def test_work_that_is_not_waiting_for_a_later_time_is_not_a_stop(row: str) -> None:
    assert stop(rows=row) is None


def test_an_alarm_that_counts_time_since_boot_is_out_of_a_hops_reach() -> None:
    since_boot = alarm("FOLLOW_UP", when_ms=20000000, kind="ELAPSED_WAKEUP")
    schedule = clockrun.read_schedule(HEAD + since_boot, "")
    assert clockrun.next_stop(schedule) is None
    assert [a.tag for a in clockrun.out_of_reach(schedule)] == ["FOLLOW_UP"]


def test_an_alarm_whose_window_has_ended_is_not_a_stop() -> None:
    assert stop(alarm("LATE", when_ms=(NOW - 3601) * 1000)) is None


@pytest.mark.parametrize(
    ("text", "seconds"),
    [("0", 0), ("+1h0m0s0ms", 3600), ("+45m0s0ms", 2700), ("+1d2h3m4s5ms", 93784), ("+500ms", 0)],
)
def test_androids_durations_are_read_in_seconds(text: str, seconds: int) -> None:
    assert clockrun.duration_seconds(text) == seconds


# --- the command the stepper calls ---------------------------------------------------------------


def dump_folder(tmp_path: Path, alarms: str, rows: str) -> Path:
    folder = tmp_path / "03-some-dump"
    folder.mkdir()
    (folder / "alarm.txt").write_text(HEAD + alarms)
    (folder / "work.txt").write_text(rows)
    return folder


def test_clock_next_prints_the_stop_for_the_stepper(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = dump_folder(tmp_path, alarm("UNEXTENDED_STREAK_APP_ICON_UPDATE"), STALE + CALENDAR)
    assert main(["clock-next", str(folder)]) == 0
    epoch, label, reason = capsys.readouterr().out.rstrip("\n").split("\t")
    assert int(epoch) == NOW + 8112
    assert label == "1206-0400-expirestalepushesworker"
    assert "04:00:12" in reason


def test_clock_next_refuses_a_folder_that_holds_no_alarm_dump(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = dump_folder(tmp_path, "", "")
    (folder / "alarm.txt").write_text("error: device offline\n")
    assert main(["clock-next", str(folder)]) == 2
    assert "dumpsys alarm" in capsys.readouterr().err


# --- a hop in a few lines -------------------------------------------------------------------------

PACKAGE = """\
    enabledComponents:
        com.duolingo.settings.NotificationPreferencesActivity
        com.duolingo.app.StreakSaverLauncherAlarmClock
        androidx.work.impl.background.systemalarm.RescheduleReceiver
    disabledComponents:
        com.duolingo.app.DefaultLauncher
"""
SHADE = (
    (FIXTURES / "dumpsys_notification_api33.txt")
    .read_text()
    .replace("com.android.shell", "com.duolingo")
)


def test_brief_says_what_the_app_has_set_and_shows_in_five_lines(tmp_path: Path) -> None:
    both = alarm("LOST_STREAK_APP_ICON_UPDATE") + alarm("FOLLOW_UP", kind="ELAPSED", window="0")
    folder = dump_folder(tmp_path, both, STALE + CALENDAR)
    (folder / "when.txt").write_text(
        "mac: 2026-12-06 22:52:32 EST (1796615552)\n"
        "device: 2026-12-06 01:45:01 EST (1796539501), uptime 10612.87 34592.71\n"
    )
    (folder / "notif.txt").write_text(SHADE)
    (folder / "package.txt").write_text(PACKAGE)
    assert clockrun.brief(folder) == [
        "== 03-some-dump: device 2026-12-06 01:45:01 EST",
        "   alarms: LOST_STREAK_APP_ICON_UPDATE 12-06 21:00:30 +60 min; FOLLOW_UP (since boot)",
        "   work: ExpireStalePushesWorker due 12-06 04:00:12 (+1 housekeeping)",
        '   shade: nrea_tag_2/2020 "nrea title two" on shell_cmd;'
        ' nrea_tag_1/2020 "nrea title one" on shell_cmd',
        "   icon: StreakSaverLauncherAlarmClock",
    ]


def test_brief_names_what_is_empty(tmp_path: Path) -> None:
    folder = dump_folder(tmp_path, "", CALENDAR)
    (folder / "notif.txt").write_text("Notification List:\n")
    (folder / "package.txt").write_text("    enabledComponents:\n        a.b.RescheduleReceiver\n")
    assert clockrun.brief(folder) == [
        "== 03-some-dump: device 2026-12-06 01:45:01",
        "   alarms: (none)",
        "   work: (+1 housekeeping)",
        "   shade: (empty)",
        "   icon: (default)",
    ]


def test_clock_brief_prints_the_lines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = dump_folder(tmp_path, alarm("LOST_STREAK_APP_ICON_UPDATE"), "")
    assert main(["clock-brief", str(folder)]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("== 03-some-dump: device 2026-12-06 01:45:01")
    assert out[1] == "   alarms: LOST_STREAK_APP_ICON_UPDATE 12-06 21:00:30 +60 min"


def test_clock_next_says_so_when_nothing_is_ahead(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    since_boot = alarm("FOLLOW_UP", when_ms=20000000, kind="ELAPSED")
    assert main(["clock-next", str(dump_folder(tmp_path, since_boot, CALENDAR))]) == 1
    out = capsys.readouterr()
    assert out.out == ""
    assert "no stop ahead" in out.err
    assert "FOLLOW_UP" in out.err and "since boot" in out.err
