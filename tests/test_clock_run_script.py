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


# --- `deliver`: one push payload of ours, offline only (ADR 0005) --------------------------------

SPEC = """\
- type: practice
  payload: {type: practice, title: "NREA test practice", notification_id: "9460"}
  variants:
    - change: {resend_driver: client}
      expect: the phone schedules its own one-hour copy
"""


def deliver(
    tmp_path: Path, *more: str, **stub: str
) -> tuple[subprocess.CompletedProcess[str], str]:
    spec = tmp_path / "g1.checked.yaml"
    spec.write_text(SPEC)
    args = (
        "deliver",
        str(tmp_path / "run"),
        "practice",
        str(spec),
        *(more or ("practice", "", "0")),
    )
    return run(tmp_path, *args, NREA_FCM_SENDER="123456", **stub)


@pytest.mark.parametrize(
    "stub",
    [
        {"STUB_AIRPLANE": "disabled"},
        {"STUB_BLOCK_RC": "1"},
        {"STUB_PING_RC": "0"},
        {"STUB_AUTO_TIME": "1"},
    ],
)
def test_deliver_refuses_a_device_that_may_be_online(tmp_path: Path, stub: dict[str, str]) -> None:
    done, log = deliver(tmp_path, **stub)
    assert done.returncode == 3
    assert "REFUSED" in done.stderr
    assert "push" not in log and "nrea-deliver" not in log
    assert not (tmp_path / "run").exists()


def test_deliver_pushes_the_script_runs_it_as_root_and_dumps(tmp_path: Path) -> None:
    done, log = deliver(tmp_path, STUB_NOW="1796539501")
    assert done.returncode == 0, done.stderr
    script = tmp_path / "run" / "payloads" / "01-practice.sh"
    text = script.read_text()
    assert "--es 'type' 'practice'" in text
    assert "--el 'google.sent_time' '1796539501000'" in text  # the device's clock, not the Mac's
    assert "--es 'from' '123456'" in text
    assert f"push {script} /data/local/tmp/nrea-deliver.sh" in log
    assert log.index("nrea-deliver.sh") < log.index("su 0 sh /data/local/tmp/nrea-deliver.sh")
    assert (tmp_path / "run" / "01-practice" / "notif.txt").exists()
    # a second delivery gets its own script and its own message id
    done, _ = deliver(tmp_path, "practice", "1", "0", STUB_NOW="1796539501")
    assert done.returncode == 0, done.stderr
    second = (tmp_path / "run" / "payloads" / "02-practice.sh").read_text()
    assert "--es 'resend_driver' 'client'" in second
    assert "1796539501000001%nrea" in text and "1796539501000002%nrea" in second


def test_deliver_stops_before_the_device_when_the_payload_cannot_be_built(tmp_path: Path) -> None:
    done, log = deliver(tmp_path, "streak_saver", "", "0")
    assert done.returncode == 2
    assert "streak_saver" in done.stderr
    assert "nrea-deliver" not in log
    assert not list((tmp_path / "run" / "payloads").glob("*.sh"))


def test_deliver_all_hands_over_every_kind_and_variant_and_keeps_a_list(tmp_path: Path) -> None:
    spec = tmp_path / "g4.checked.yaml"
    spec.write_text(SPEC + "- type: follow back\n  payload: {type: follow back}\n")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "frida-events.jsonl").write_text("{}\n{}\n{}\n")
    stub = with_alarm(tmp_path, STUB_NOW="77", NREA_FCM_SENDER="1")
    done, log = run(tmp_path, "deliver-all", str(run_dir), str(spec), "0", **stub)
    assert done.returncode == 0, done.stderr
    assert log.count("su 0 sh /data/local/tmp/nrea-deliver.sh") == 3
    # the offline check runs before every single delivery
    assert log.count("airplane-mode") >= 3
    rows = [r.split("\t") for r in (run_dir / "deliveries.tsv").read_text().splitlines()]
    assert [r[:3] for r in rows] == [
        ["01-practice", "practice", ""],
        ["02-practice-v1", "practice", "1"],
        ["03-follow-back", "follow back", ""],
    ]
    # each row says when it was delivered and where its events start in the hooks' file
    assert all(r[3] == "77" and r[4] == "3" for r in rows)
    assert (run_dir / "03-follow-back" / "notif.txt").exists()
    assert "== 01-practice: device" in done.stdout  # the short form of each dump


def test_deliver_all_stops_at_the_first_refusal(tmp_path: Path) -> None:
    spec = tmp_path / "g1.checked.yaml"
    spec.write_text(SPEC)
    done, log = run(
        tmp_path, "deliver-all", str(tmp_path / "run"), str(spec), "0", STUB_PING_RC="0"
    )
    assert done.returncode == 3
    assert "nrea-deliver" not in log
