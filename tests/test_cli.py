from __future__ import annotations

import os
from pathlib import Path

import pytest

from nrea.cli import main
from nrea.paths import RepoPaths

from .conftest import FIXTURES


def test_status_and_validate_on_temp_repo(
    repo: RepoPaths, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(repo.root)
    assert main(["validate"]) == 0
    assert main(["status"]) == 0
    assert "notification-rea status" in capsys.readouterr().out


def test_evidence_add_cli(
    repo: RepoPaths, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(repo.root)
    rc = main(
        [
            "evidence",
            "add",
            "--kind",
            "publication",
            "--title",
            "Some paper",
            "--source",
            "https://example.com",
            "--summary",
            "describes reminders",
        ]
    )
    assert rc == 0
    assert capsys.readouterr().out.strip() == "EV-0001"


def test_notif_log_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "events.jsonl"
    assert main(["notif-log", str(FIXTURES / "dumpsys_notification.txt"), "--out", str(out)]) == 0
    assert out.read_text().count("\n") == 2
    assert os.fspath(out) in capsys.readouterr().out
