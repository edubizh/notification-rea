"""Every Android push kind of the build under study has one type in the notification catalog.

The P4 gate (2026-12-25) counted that by hand: 7 of the code's 65 kinds had a catalog type. An
entry now names its kinds in `android_push_kinds`, and these tests hold the catalog against the
table of kinds in the Android notes (Q-091).
"""

from __future__ import annotations

import re

import yaml

from nrea.paths import RepoPaths
from nrea.validate import validate

from .conftest import REPO

NOTES = REPO / "findings" / "android" / "README.md"
HEADING = "### The 65 kinds of push in 6.106.7"

# Type strings that Duolingo's server sent our install and that are no value of this build's
# NotificationType (EV-0243, EV-0258; the build does hold the string `year_in_review`, at eight
# sites outside the type: EV-0358): they may have a catalog type, and the notes' table of the 65
# kinds does not list them. `notify_promo`, received on 2026-12-30, is not in the list of the 65
# kinds either (EV-0372, EV-0069); whether the build holds the string elsewhere was not searched.
OUTSIDE_THE_BUILD = {"year_in_review", "silent_tracking_push", "notify_promo"}


def _kinds_in_the_notes() -> list[str]:
    """The backticked names in the rows of the notes' table of kinds, in order."""
    section = NOTES.read_text().split(HEADING, 1)[1]
    rows = []
    for line in section.splitlines():
        if line.startswith("|"):
            rows.append(line)
        elif rows:
            break
    cells = [row.split("|")[2] for row in rows[2:]]  # past the header and its rule
    return [name for cell in cells for name in re.findall(r"`([^`]+)`", cell)]


def _entry(id_: str, kinds: list[str]) -> dict[str, object]:
    return {
        "id": id_,
        "name": id_,
        "surfaces": ["android_push"],
        "delivery": "server_push",
        "trigger": "t",
        "confidence": "inferred",
        "evidence": ["EV-0001"],
        "android_push_kinds": kinds,
    }


def _repo_with(repo: RepoPaths, entries: list[dict[str, object]]) -> RepoPaths:
    evidence = {
        "id": "EV-0001",
        "kind": "apk-static",
        "title": "a title",
        "collected": "2026-12-25",
        "source": "a build",
        "summary": "a summary of the thing",
    }
    repo.evidence_index.write_text(yaml.safe_dump({"version": 1, "evidence": [evidence]}))
    repo.notifications.write_text(yaml.safe_dump({"version": 1, "notifications": entries}))
    return repo


def test_an_entry_may_name_its_android_push_kinds(repo: RepoPaths) -> None:
    report = validate(_repo_with(repo, [_entry("N-A", ["practice", "streak_saver"])]))
    assert report.ok, report.errors


def test_a_push_kind_named_by_two_entries_fails(repo: RepoPaths) -> None:
    entries = [_entry("N-A", ["practice", "streak_saver"]), _entry("N-B", ["leagues", "practice"])]
    report = validate(_repo_with(repo, entries))
    assert any(
        "android push kind practice is named by N-A and N-B" in error for error in report.errors
    ), report.errors


def test_the_notes_table_lists_65_kinds_once_each() -> None:
    kinds = _kinds_in_the_notes()
    assert len(kinds) == 65
    assert len(set(kinds)) == 65


def test_every_push_kind_of_the_build_has_a_catalog_type() -> None:
    catalog = yaml.safe_load(RepoPaths(REPO).notifications.read_text())["notifications"]
    typed = {kind for entry in catalog for kind in entry.get("android_push_kinds", [])}
    kinds = set(_kinds_in_the_notes())
    assert sorted(kinds - typed) == []
    assert sorted(typed - kinds - OUTSIDE_THE_BUILD) == []
