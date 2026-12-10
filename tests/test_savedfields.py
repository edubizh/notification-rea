"""Single fields of the test install's saved files, with every id masked before it is printed."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nrea import savedfields
from nrea.cli import main

USER = 123456789012345  # fifteen digits, the shape of a Duolingo user id
DEVICE = "ab" * 32


def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        out.append(byte | (0x80 if n else 0))
        if not n:
            return bytes(out)


def field(number: int, wire: int, payload: bytes) -> bytes:
    head = varint(number << 3 | wire)
    return head + (varint(len(payload)) + payload if wire == 2 else payload)


def pref(key: str, value: bytes) -> bytes:
    """One entry of an androidx datastore preferences file."""
    return field(1, 2, field(1, 2, key.encode()) + field(2, 2, value))


def long_value(n: int) -> bytes:
    return field(4, 0, varint(n))


def text_value(text: str) -> bytes:
    return field(5, 2, text.encode())


@pytest.fixture
def pulled(tmp_path: Path) -> Path:
    (tmp_path / f"user_{USER}_app_icon.preferences_pb").write_bytes(
        pref("user_id", long_value(USER))
        + pref("app_icon_component_name", text_value("com.duolingo.app.StreakFrozenLauncher2"))
        + pref("last_refresh_time", long_value(1796198476940))
        + pref(f"seen_by_{USER}", text_value(f"device {DEVICE}"))
        + pref("theme", text_value("dark"))
    )
    (tmp_path / "saved-user.json").write_text(
        json.dumps(
            {
                "id": USER,
                "username": "someone",
                "streakData": {"length": 1, "updatedTimestamp": 1796230800},
                "trackingProperties": {"num_item_streak_freeze": 2.0, "distinct_id": str(USER)},
            }
        )
    )
    (tmp_path / f"user_{USER}_active_state.xml").write_text(
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        '    <long name="last_user_active_timestamp" value="1796198310" />\n'
        f'    <long name="owner" value="{USER}" />\n</map>\n'
    )
    return tmp_path


def test_no_id_survives_in_any_form(pulled: Path) -> None:
    # 2026-12-09: an ad-hoc reader masked ids in text and printed a numeric user_id as it was.
    for everything in (False, True):
        out = savedfields.render(pulled, everything=everything)
        assert str(USER) not in out
        assert DEVICE not in out
    assert "user_id = int <id>" in savedfields.render(pulled, everything=True)


def test_the_fields_of_interest_are_printed_and_the_rest_only_on_request(pulled: Path) -> None:
    out = savedfields.render(pulled)
    assert "app_icon_component_name = string com.duolingo.app.StreakFrozenLauncher2" in out
    assert "streakData.length = 1" in out
    assert "trackingProperties.num_item_streak_freeze = 2.0" in out
    assert "last_user_active_timestamp = 1796198310" in out
    assert "theme" not in out and "username" not in out
    assert "theme = string dark" in savedfields.render(pulled, everything=True)


def test_a_time_is_also_given_as_a_local_date(pulled: Path) -> None:
    out = savedfields.render(pulled)
    assert "last_refresh_time = int 1796198476940  = 2026-12-0" in out
    assert "streakData.updatedTimestamp = 1796230800  = 2026-12-0" in out
    assert "last_user_active_timestamp = 1796198310  = 2026-12-0" in out


def test_file_names_are_masked_too(pulled: Path) -> None:
    out = savedfields.render(pulled)
    assert "user_<id>_app_icon.preferences_pb" in out


def test_a_file_that_does_not_parse_is_named_and_skipped(pulled: Path) -> None:
    (pulled / "broken.preferences_pb").write_bytes(b"\xff\xff\xff")
    (pulled / "broken.json").write_text("{not json")
    out = savedfields.render(pulled)
    assert "broken.preferences_pb" in out and "broken.json" in out
    assert out.count("(could not be read") == 2


def test_the_command_prints_the_folder(pulled: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["saved-fields", str(pulled)]) == 0
    out = capsys.readouterr().out
    assert "streakData.length = 1" in out and str(USER) not in out
