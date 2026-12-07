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


def test_runjob_checks_offline_first(tmp_path: Path) -> None:
    done, log = run(
        tmp_path, "runjob", str(tmp_path / "run"), "stale", "42", "0", STUB_AIRPLANE="disabled"
    )
    assert done.returncode == 3
    assert "jobscheduler run" not in log
    done, log = run(tmp_path, "runjob", str(tmp_path / "run"), "stale", "42", "0")
    assert done.returncode == 0, done.stderr
    assert "cmd jobscheduler run -f com.duolingo 42" in log
