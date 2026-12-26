"""Every catalog entry carries the fields that the mission's Definition of Done lists.

The P8 gate (2026-12-25) counted them by hand: 149 keys were missing over 37 of the 39
notification types and 34 over 18 of the 28 asks, and no file said that a missing key meant "not
known". These tests hold the two catalogs as they stand: each field is there and holds either a
statement or an explicit "Not known: ...". They also hold that every email switch and every push
switch the platform notes name is named by an entry of the notification catalog, that the
psychology file's table of levers equals the catalog's, and that the field which lists an entry's
questions is no longer called open (all but two of those questions are answered).

The schemas do not require these keys, so that a test may still build a small entry.
"""

from __future__ import annotations

import re
from typing import Any

import yaml

from nrea.paths import RepoPaths

from .conftest import REPO

# docs/00-mission.md, D1: trigger, timing, conditions, suppression, channel, copy examples, user
# controls, levers, confidence, evidence. The schema already requires trigger, confidence and
# evidence; the channel is asked of the entries that have one, the Android ones.
NOTIFICATION_FIELDS = (
    "timing",
    "conditions",
    "suppression",
    "copy_examples",
    "user_controls",
    "psych_levers",
)
ANDROID_SURFACES = {"android_push", "local_android"}

# docs/00-mission.md, D2: its exact moment, copy, what happens on accept and on decline, and the
# re-ask policy. The schema already requires the moment.
ASK_FIELDS = ("ui_copy", "on_accept", "on_decline", "reask_policy")

# Names in the notes that begin with "email" or "push" and are no switch for a kind of mail or of
# push: the state of the address, two fields inside the web's map of reminder settings, and the
# browser's own push interface.
NOT_A_SWITCH = {"emailVerified", "emailEnabled", "pushEnabled", "pushManager"}
# docs/00-mission.md, D7: each lever, and where it is used, with ids. The psychology file holds
# one table that lists, for every lever of the schema, the catalog entries that carry it.
PSYCHOLOGY = REPO / "findings" / "psychology.md"
LEVER_INDEX = "**The notification catalog's entries, by lever.**"

NOTES_WITH_SWITCHES = (
    REPO / "findings" / "web" / "README.md",
    REPO / "findings" / "traffic" / "README.md",
    REPO / "findings" / "ios" / "README.md",
    REPO / "findings" / "android" / "README.md",
)


def _notifications() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = yaml.safe_load(RepoPaths(REPO).notifications.read_text())[
        "notifications"
    ]
    return entries


def _asks() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = yaml.safe_load(RepoPaths(REPO).asks.read_text())["asks"]
    return entries


def _is_stated(value: object) -> bool:
    """A statement, or a list of statements: never empty, never only blanks."""
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return bool(value) and all(isinstance(item, str) and item.strip() for item in value)
    return False


def _gaps(entries: list[dict[str, Any]], fields: tuple[str, ...]) -> list[str]:
    return [
        f"{entry['id']}: {field}"
        for entry in entries
        for field in fields
        if not _is_stated(entry.get(field))
    ]


def test_every_notification_type_carries_the_missions_fields() -> None:
    assert _gaps(_notifications(), NOTIFICATION_FIELDS) == []


def test_every_android_type_names_its_channel() -> None:
    android = [e for e in _notifications() if ANDROID_SURFACES & set(e["surfaces"])]
    assert _gaps(android, ("android_channel",)) == []


def test_a_type_without_a_lever_says_none_and_nothing_else() -> None:
    mixed = [
        entry["id"]
        for entry in _notifications()
        if "none" in (entry.get("psych_levers") or []) and entry["psych_levers"] != ["none"]
    ]
    assert mixed == []


def test_every_ask_carries_the_missions_fields() -> None:
    assert _gaps(_asks(), ASK_FIELDS) == []


def test_no_entry_calls_its_questions_open() -> None:
    entries = _notifications() + _asks()
    assert [entry["id"] for entry in entries if "open_questions" in entry] == []


def test_every_email_and_push_switch_in_the_notes_is_named_in_the_catalog() -> None:
    named: set[str] = set()
    for notes in NOTES_WITH_SWITCHES:
        named |= set(re.findall(r"`((?:email|push)[A-Z][A-Za-z]*)`", notes.read_text()))
    catalog = RepoPaths(REPO).notifications.read_text()
    assert sorted(name for name in named - NOT_A_SWITCH if name not in catalog) == []


def _lever_index() -> dict[str, set[str]]:
    """The psychology file's table of levers: each lever's name with the entry ids its row lists."""
    section = PSYCHOLOGY.read_text().split(LEVER_INDEX, 1)[1]
    rows: list[str] = []
    for line in section.splitlines():
        if line.startswith("|"):
            rows.append(line)
        elif rows:
            break
    index: dict[str, set[str]] = {}
    for row in rows[2:]:  # past the header and its rule
        cells = row.split("|")
        index[cells[1].strip().strip("`")] = set(re.findall(r"`(N-[A-Z0-9-]+)`", cells[3]))
    return index


def test_the_psychology_file_lists_every_entry_under_each_lever_it_carries() -> None:
    carried: dict[str, set[str]] = {}
    for entry in _notifications():
        for lever in entry["psych_levers"]:
            carried.setdefault(lever, set()).add(entry["id"])
    # A lever that no notification entry holds has a row with no id (it is read into asks only).
    assert {lever: ids for lever, ids in _lever_index().items() if ids} == carried
