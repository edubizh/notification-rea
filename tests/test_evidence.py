"""Registering evidence: an entry that would break the registry is refused before it is written."""

from __future__ import annotations

from typing import Any

import pytest

from nrea import evidence, yamlio
from nrea.cli import main
from nrea.paths import RepoPaths

ENTRY: dict[str, Any] = {
    "kind": "publication",
    "source": "https://example.com",
    "summary": "describes reminders",
}
TOO_LONG = "x" * 161  # schemas/evidence.schema.json allows 160


def registered(repo: RepoPaths) -> list[dict[str, Any]]:
    return list(yamlio.load(repo.evidence_index)["evidence"])


def test_a_valid_entry_is_registered(repo: RepoPaths) -> None:
    assert evidence.add(repo, title="Some paper", **ENTRY) == "EV-0001"
    assert [e["title"] for e in registered(repo)] == ["Some paper"]


def test_an_entry_that_breaks_the_schema_is_refused_and_nothing_is_written(repo: RepoPaths) -> None:
    # 2026-11-30: an agent registered a 190-character title, and from then on the whole registry
    # failed to validate, so every citation in the repo looked unknown.
    with pytest.raises(ValueError, match="title"):
        evidence.add(repo, title=TOO_LONG, **ENTRY)
    assert registered(repo) == []


def test_a_refused_entry_does_not_use_up_an_id(repo: RepoPaths) -> None:
    with pytest.raises(ValueError):
        evidence.add(repo, title=TOO_LONG, **ENTRY)
    assert evidence.add(repo, title="Some paper", **ENTRY) == "EV-0001"


def test_the_cli_reports_a_refused_entry_and_exits_nonzero(
    repo: RepoPaths, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(repo.root)
    args = ["evidence", "add", "--kind", "publication", "--source", "https://example.com"]
    rc = main([*args, "--title", TOO_LONG, "--summary", "describes reminders"])
    captured = capsys.readouterr()
    assert rc == 1
    assert captured.out == ""
    assert "refused" in captured.err and "title" in captured.err
    assert registered(repo) == []
