from __future__ import annotations

from pathlib import Path

from nrea.notiflog import merge_dumps, parse_dump, to_jsonl

from .conftest import FIXTURES

DUMP = FIXTURES / "dumpsys_notification.txt"


def test_parses_active_and_archived_records() -> None:
    events = parse_dump(DUMP.read_text(), package="com.duolingo")
    assert len(events) == 2
    first, second = events
    assert first.channel == "practice_reminder"
    assert first.id == 1 and first.tag is None and first.importance == 4
    assert first.title == "Hi, it's Duo."
    assert first.big_text and "12 day streak" in first.big_text
    assert first.category == "reminder"
    assert first.post_time_ms == 1764590400000
    assert second.channel == "streak_saver" and second.tag == "streak"
    assert second.title == "Your streak is in danger!"
    assert second.post_time_ms == 1764604800000


def test_package_filter_and_all() -> None:
    assert len(parse_dump(DUMP.read_text())) == 3


def test_merge_dedupes_repeated_polls(tmp_path: Path) -> None:
    a, b = tmp_path / "a.txt", tmp_path / "b.txt"
    a.write_text(DUMP.read_text())
    b.write_text(DUMP.read_text())
    events = merge_dumps([a, b], package="com.duolingo")
    assert len(events) == 2
    assert [e.post_time_ms for e in events] == sorted(e.post_time_ms or 0 for e in events)
    assert to_jsonl(events).count("\n") == 2
