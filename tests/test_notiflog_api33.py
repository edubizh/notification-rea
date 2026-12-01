"""The parser against a real dump: `dumpsys notification --noredact` on the duo-root image (API 33).

The fixture holds the two records of test notifications that were posted from the shell on
2026-11-30 (EV-0032). Nothing in it comes from Duolingo.
"""

from __future__ import annotations

from pathlib import Path

from nrea.notiflog import merge_dumps, parse_dump

from .conftest import FIXTURES

API33 = (FIXTURES / "dumpsys_notification_api33.txt").read_text()
SHELL = "com.android.shell"
MARK = "    NotificationRecord("


def with_autogroup_summary(text: str) -> str:
    """Append the summary Android adds on its own once an app has several notifications."""
    last = MARK + text.split(MARK)[-1]
    summary = (
        last.replace("id=2020 tag=nrea_tag_1", "id=2147483647 tag=ranker_group")
        .replace("|2020|nrea_tag_1|", "|2147483647|ranker_group|")
        .replace("\n      flags=0x0\n", "\n      flags=0x700\n")
    )
    assert summary != last
    return text + summary


def test_the_real_api33_dump_yields_both_test_notifications() -> None:
    events = parse_dump(API33, package=SHELL)
    assert [(e.tag, e.title, e.text) for e in events] == [
        ("nrea_tag_2", "nrea title two", "nrea body two"),
        ("nrea_tag_1", "nrea title one", "nrea body text one"),
    ]
    first = events[0]
    assert first.id == 2020
    assert first.importance == 3
    assert first.channel == "shell_cmd"
    assert first.key == "0|com.android.shell|2020|nrea_tag_2|2000"


def test_the_flags_of_a_record_are_read_from_its_own_line() -> None:
    # Each record also has an audio-attributes line with flags=0x800, which must not win.
    assert [e.flags for e in parse_dump(API33, package=SHELL)] == [0, 0]


def test_post_time_is_the_creation_time_the_system_recorded() -> None:
    second = parse_dump(API33, package=SHELL)[1]
    # In this record the app's `when` is 1 ms earlier than the system's creation time.
    assert second.when_ms == 1796087871696
    assert second.post_time_ms == 1796087871697
    assert second.update_time_ms == 1796087871697


def test_post_time_ignores_a_when_value_that_the_app_set_itself() -> None:
    text = API33.replace("when=1796087871696", "when=1000000000000")
    second = parse_dump(text, package=SHELL)[1]
    assert second.when_ms == 1000000000000
    assert second.post_time_ms == 1796087871697


def test_androids_own_autogroup_summary_is_left_out_by_default() -> None:
    text = with_autogroup_summary(API33)
    assert len(parse_dump(text, package=SHELL)) == 2
    kept = parse_dump(text, package=SHELL, keep_autogroup_summaries=True)
    assert [e.tag for e in kept] == ["nrea_tag_2", "nrea_tag_1", "ranker_group"]


def test_a_notification_that_was_updated_is_a_new_event_when_dumps_are_merged(
    tmp_path: Path,
) -> None:
    later = API33.replace("mUpdateTimeMs=1796087871697", "mUpdateTimeMs=1796087999000")
    first, second = tmp_path / "a.txt", tmp_path / "b.txt"
    first.write_text(API33)
    second.write_text(later)
    events = merge_dumps([first, second], package=SHELL)
    assert [(e.tag, e.update_time_ms) for e in events] == [
        ("nrea_tag_1", 1796087871697),
        ("nrea_tag_2", 1796087871717),
        ("nrea_tag_1", 1796087999000),
    ]
