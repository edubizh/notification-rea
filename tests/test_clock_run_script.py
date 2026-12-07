"""scripts/clock-run.sh moves the device's clock only on a device shown to be offline.

No device is used: the script's adb is a stub that answers from the environment and logs every call.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from .conftest import REPO

SCRIPT = REPO / "scripts" / "clock-run.sh"

STUB = r"""#!/usr/bin/env bash
echo "$*" >>"$STUB_LOG"
case "$*" in
  *"airplane-mode"*) echo "${STUB_AIRPLANE:-enabled}";;
  *"iptables -w -C"*) exit "${STUB_BLOCK_RC:-0}";;
  *"ping "*) exit "${STUB_PING_RC:-1}";;
  *"settings get global auto_time"*) echo "${STUB_AUTO_TIME:-0}";;
  *"dumpsys alarm"*) cat "${STUB_ALARM:-/dev/null}"; [ -n "${STUB_ALARM:-}" ] || echo "stub";;
  *"date -d"*) echo "${STUB_TARGET:-2000}";;
  *"date +%s"*) echo "${STUB_NOW:-1000}";;
  *"date @"*) ;;
  *"date "*) echo "2026-12-04 00:59:35 EST";;
  *) echo "stub output";;
esac
"""


def run(tmp_path: Path, *args: str, **stub: str) -> tuple[subprocess.CompletedProcess[str], str]:
    adb = tmp_path / "adb"
    adb.write_text(STUB)
    adb.chmod(0o755)
    log = tmp_path / "adb.log"
    env = {**os.environ, "CLOCK_RUN_ADB": str(adb), "STUB_LOG": str(log), **stub}
    done = subprocess.run(
        ["bash", str(SCRIPT), *args], env=env, capture_output=True, text=True, check=False
    )
    return done, log.read_text() if log.exists() else ""


def step(tmp_path: Path, **stub: str) -> tuple[subprocess.CompletedProcess[str], str]:
    return run(tmp_path, "step", str(tmp_path / "run"), "icon", "2026-12-04 00:59:35", "0", **stub)


@pytest.mark.parametrize(
    ("stub", "reason"),
    [
        ({"STUB_AIRPLANE": "disabled"}, "airplane mode"),
        ({"STUB_BLOCK_RC": "1"}, "packet block"),
        ({"STUB_PING_RC": "0"}, "ping"),
        ({"STUB_AUTO_TIME": "1"}, "automatic time"),
    ],
)
def test_step_refuses_a_device_that_may_be_online(
    tmp_path: Path, stub: dict[str, str], reason: str
) -> None:
    done, log = step(tmp_path, **stub)
    assert done.returncode == 3
    assert "REFUSED" in done.stderr and reason in done.stderr
    assert "date @" not in log
    assert not (tmp_path / "run").exists()


def test_step_refuses_a_hop_backwards(tmp_path: Path) -> None:
    done, log = step(tmp_path, STUB_NOW="2000", STUB_TARGET="2000")
    assert done.returncode == 4
    assert "date @" not in log


def test_step_moves_the_clock_to_the_devices_reading_of_the_target_and_dumps(
    tmp_path: Path,
) -> None:
    done, log = step(tmp_path, STUB_NOW="1000", STUB_TARGET="8200")
    assert done.returncode == 0, done.stderr
    assert "su 0 date @8200" in log
    # the cached process is dropped before the hop, the way Android drops one, never force-stopped
    assert log.index("am kill com.duolingo") < log.index("su 0 date @8200")
    assert "force-stop" not in log
    assert "+2 h 0 min" in done.stdout
    folder = tmp_path / "run" / "01-icon"
    for name in ("when.txt", "alarm.txt", "jobs.txt", "notif.txt", "package.txt", "work.txt"):
        assert (folder / name).read_text(), name
    # a second dump takes the next number
    done, _ = run(tmp_path, "dump", str(tmp_path / "run"), "again")
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "run" / "02-again" / "alarm.txt").exists()


# --- `next` and `until`: the stepper finds the stop itself ---------------------------------------

NOW = 1796539501  # 2026-12-06 01:45:01 EST, the clock of the alarm dump below
WINDOW_END = 1796608830 + 3600  # the alarm is set for 21:00:30 with a window of an hour
ALARM = """\
  nowRTC=1796539501153=2026-12-06 01:45:01.153 nowELAPSED=10612890
    RTC_WAKEUP #28: Alarm{59c3f68 type 0 origWhen 1796608830000 whenElapsed 79941737 com.duolingo}
      tag=*walarm*:com.duolingo.action.UNEXTENDED_STREAK_APP_ICON_UPDATE
      type=RTC_WAKEUP origWhen=2026-12-06 21:00:30.000 window=+1h0m0s0ms repeatInterval=0 count=0
"""
LABEL = "1206-2200-unextended-streak-app-icon-update"


def with_alarm(tmp_path: Path, text: str = ALARM, **stub: str) -> dict[str, str]:
    dump = tmp_path / "alarm-dump.txt"
    dump.write_text(text)
    return {"STUB_ALARM": str(dump), "STUB_NOW": str(NOW), **stub}


def test_next_hops_to_one_second_past_the_end_of_the_alarms_window(tmp_path: Path) -> None:
    done, log = run(tmp_path, "next", str(tmp_path / "run"), "0", **with_alarm(tmp_path))
    assert done.returncode == 0, done.stderr
    assert f"su 0 date @{WINDOW_END + 1}" in log
    assert log.index("am kill com.duolingo") < log.index("su 0 date @")
    assert "next stop: alarm UNEXTENDED_STREAK_APP_ICON_UPDATE" in done.stdout
    # the hop's dump is named after the stop, and printed in a few lines
    assert (tmp_path / "run" / f"01-{LABEL}" / "alarm.txt").exists()
    assert f"== 01-{LABEL}: device" in done.stdout
    assert "   icon: " in done.stdout


def test_next_refuses_a_device_that_may_be_online(tmp_path: Path) -> None:
    stub = with_alarm(tmp_path, STUB_AIRPLANE="disabled")
    done, log = run(tmp_path, "next", str(tmp_path / "run"), "0", **stub)
    assert done.returncode == 3
    assert "REFUSED" in done.stderr
    assert "date @" not in log


def test_next_moves_nothing_when_no_stop_is_ahead(tmp_path: Path) -> None:
    stub = with_alarm(tmp_path, ALARM.splitlines()[0] + "\n")
    done, log = run(tmp_path, "next", str(tmp_path / "run"), "0", **stub)
    assert done.returncode == 5
    assert "no stop ahead" in done.stderr
    assert "date @" not in log


def test_until_does_not_hop_to_a_stop_that_lies_after_the_given_time(tmp_path: Path) -> None:
    stub = with_alarm(tmp_path, STUB_TARGET=str(WINDOW_END))  # the given time, a second too early
    done, log = run(
        tmp_path, "until", str(tmp_path / "run"), "2026-12-06 22:00:30", "9", "0", **stub
    )
    assert done.returncode == 0, done.stderr
    assert "date @" not in log
    assert "lies after 2026-12-06 22:00:30" in done.stdout


def test_until_stops_at_its_limit_of_hops(tmp_path: Path) -> None:
    # The stub's device never changes, so every look finds the same stop: only the limit ends it.
    stub = with_alarm(tmp_path, STUB_TARGET=str(WINDOW_END + 86400))
    done, log = run(
        tmp_path, "until", str(tmp_path / "run"), "2026-12-07 22:00:30", "2", "0", **stub
    )
    assert done.returncode == 0, done.stderr
    assert log.count(f"su 0 date @{WINDOW_END + 1}") == 2
    assert "2 hops, the limit" in done.stdout
    assert (tmp_path / "run" / f"02-{LABEL}").is_dir()


def test_until_checks_offline_before_every_hop(tmp_path: Path) -> None:
    stub = with_alarm(tmp_path, STUB_TARGET=str(WINDOW_END + 86400), STUB_PING_RC="0")
    done, log = run(
        tmp_path, "until", str(tmp_path / "run"), "2026-12-07 22:00:30", "2", "0", **stub
    )
    assert done.returncode == 3
    assert "date @" not in log


def test_runjob_checks_offline_first(tmp_path: Path) -> None:
    done, log = run(
        tmp_path, "runjob", str(tmp_path / "run"), "stale", "42", "0", STUB_AIRPLANE="disabled"
    )
    assert done.returncode == 3
    assert "jobscheduler run" not in log
    done, log = run(tmp_path, "runjob", str(tmp_path / "run"), "stale", "42", "0")
    assert done.returncode == 0, done.stderr
    assert "cmd jobscheduler run -f com.duolingo 42" in log
