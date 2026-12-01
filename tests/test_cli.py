from __future__ import annotations

import os
from pathlib import Path

import pytest

from nrea.cli import main
from nrea.paths import RepoPaths

from . import test_sim_validate as sim_fixture
from .conftest import FIXTURES, REPO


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


def test_sim_list_names_the_scenarios(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(REPO)
    assert main(["sim", "list"]) == 0
    assert "lapsed" in capsys.readouterr().out


def test_sim_run_prints_a_transcript(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(REPO)
    assert main(["sim", "run", "lapsed"]) == 0
    assert capsys.readouterr().out.startswith("# Transcript: lapsed\n")


def test_sim_run_rejects_an_unknown_scenario(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(REPO)
    assert main(["sim", "run", "no-such-scenario"]) == 1
    assert "lapsed" in capsys.readouterr().err


def test_sim_run_all_write_writes_one_transcript_per_scenario(
    repo: RepoPaths, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    sim_fixture.write_rules(repo, [sim_fixture.rule()], {"streak_saver_time": sim_fixture.param()})
    sim_fixture.scenario(repo)
    monkeypatch.chdir(repo.root)
    assert main(["sim", "run", "--all", "--write"]) == 0
    written = repo.transcripts / "demo.md"
    assert written.read_text().startswith("# Transcript: demo\n")
    assert "demo.md" in capsys.readouterr().out
