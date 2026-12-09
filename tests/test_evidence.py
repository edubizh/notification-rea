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


# --- amending an entry: under the same lock and the same schema check as adding one ---------------


def test_an_amendment_replaces_the_summary_and_keeps_the_rest(repo: RepoPaths) -> None:
    evidence.add(repo, title="Some paper", **ENTRY)
    evidence.add(repo, title="Another paper", **ENTRY)
    before = registered(repo)
    evidence.amend(repo, "EV-0001", summary="describes reminders. Amended: one user: only")
    after = registered(repo)
    assert after[0]["summary"] == "describes reminders. Amended: one user: only"
    assert {k: v for k, v in after[0].items() if k != "summary"} == {
        k: v for k, v in before[0].items() if k != "summary"
    }
    assert after[1] == before[1]
    # the registry still loads after a summary with a colon and a space (2026-12-09: a hand edit
    # with one broke the file's YAML and every citation check with it)
    assert yamlio.load(repo.evidence_index)["version"] == 1


def test_an_amendment_can_attach_an_artifact_and_hashes_it(repo: RepoPaths) -> None:
    evidence.add(repo, title="Some paper", **ENTRY)
    saved = repo.root / "workspace" / "osint" / "page.md"
    saved.parent.mkdir(parents=True)
    saved.write_text("the page as fetched")
    evidence.amend(repo, "EV-0001", artifact="workspace/osint/page.md")
    entry = registered(repo)[0]
    assert entry["artifact"] == "workspace/osint/page.md"
    assert len(entry["sha256"]) == 64
    assert entry["summary"] == ENTRY["summary"]


def test_an_amendment_that_breaks_the_schema_or_names_no_entry_writes_nothing(
    repo: RepoPaths,
) -> None:
    evidence.add(repo, title="Some paper", **ENTRY)
    before = repo.evidence_index.read_text()
    with pytest.raises(ValueError, match="summary"):
        evidence.amend(repo, "EV-0001", summary="short")
    with pytest.raises(ValueError, match="title"):
        evidence.amend(repo, "EV-0001", title=TOO_LONG)
    with pytest.raises(ValueError, match="EV-0002"):
        evidence.amend(repo, "EV-0002", summary="describes something else entirely")
    with pytest.raises(ValueError, match="nothing to amend"):
        evidence.amend(repo, "EV-0001")
    assert repo.evidence_index.read_text() == before


def test_the_cli_amends_from_a_file(
    repo: RepoPaths, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(repo.root)
    evidence.add(repo, title="Some paper", **ENTRY)
    text = repo.root / "workspace" / "EV-0001.txt"
    text.write_text("describes reminders, as amended on 2026-12-09\n")
    assert main(["evidence", "amend", "EV-0001", "--summary-file", str(text)]) == 0
    assert registered(repo)[0]["summary"] == "describes reminders, as amended on 2026-12-09"
    assert "EV-0001 amended" in capsys.readouterr().out
    assert main(["evidence", "amend", "EV-0009", "--summary-file", str(text)]) == 1
    assert "EV-0009" in capsys.readouterr().err
