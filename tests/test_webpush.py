"""The reader of a web-push watch prints no id of the test user."""

from __future__ import annotations

import json
from pathlib import Path

from nrea.webpush import flatten, mask_value, timeline

UID = 123456789012345
SENT = 1797215400  # 2026-12-14T02:30:00Z


def _raw(tmp_path: Path) -> Path:
    payload = {
        "title": "Hi! It's Duo.",
        "body": "Keep your 12 day streak going",
        "icon": "/images/notifications/duo.png",
        "$target": UID,
        "track": {
            "notification received": {
                "notification_type": "practice",
                "sent_timestamp": SENT,
                "sample_id": 4242424242,
            }
        },
    }
    rows = [
        {"ts": "2026-12-14T03:13:01.000Z", "kind": "watch-start", "port": 9231},
        {
            "ts": "2026-12-14T03:13:04.466Z",
            "kind": "background-event",
            "event": {
                "timestamp": 1797217984.463,
                "origin": "https://www.duolingo.com/",
                "service": "pushMessaging",
                "eventName": "Push message received",
                "instanceId": f"0:17972179{UID}%abc",
                "eventMetadata": [
                    {"key": "Was Encrypted", "value": "Yes"},
                    {"key": "Payload", "value": json.dumps(payload)},
                ],
            },
        },
        {
            "ts": "2026-12-14T03:13:04.480Z",
            "kind": "background-event",
            "event": {
                "timestamp": 1797217984.479,
                "origin": "https://www.duolingo.com/",
                "service": "notifications",
                "eventName": "Notification displayed",
                "instanceId": "p#https://www.duolingo.com/#0renotify",
                "eventMetadata": [
                    {"key": "Title", "value": "Hi! It's Duo."},
                    {"key": "Body", "value": "Keep your 12 day streak going"},
                ],
            },
        },
        {
            "ts": "2026-12-14T03:13:04.479Z",
            "kind": "request",
            "target": "service_worker",
            "method": "POST",
            "url": "https://excess.duolingo.com/",
            "postData": json.dumps(
                {
                    "attributes": {"distinct_id": UID, "Client": "web"},
                    "event_timestamp": SENT * 1000,
                    "event_type": "notification received",
                }
            ),
        },
        {"ts": "2026-12-14T03:13:04.600Z", "kind": "response", "status": 200},
    ]
    path = tmp_path / "raw.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return path


def test_no_id_reaches_the_output(tmp_path: Path) -> None:
    text = "\n".join(timeline(_raw(tmp_path), payload=True))
    assert str(UID) not in text
    assert "4242424242" not in text
    assert "$target = <id>" in text
    assert "attributes.distinct_id = <id>" in text


def test_copy_types_and_times_are_kept(tmp_path: Path) -> None:
    text = "\n".join(timeline(_raw(tmp_path), payload=True))
    assert "Keep your 12 day streak going" in text
    assert 'track.notification received.notification_type = "practice"' in text
    assert "track.notification received.sent_timestamp = 2026-12-14T02:30:00Z" in text
    assert "event_timestamp = 2026-12-14T02:30:00Z" in text
    assert "request by service_worker  POST excess.duolingo.com/" in text
    assert "response 200" in text


def test_without_payload_only_the_keys_are_listed(tmp_path: Path) -> None:
    lines = timeline(_raw(tmp_path))
    assert any(
        line.strip().startswith("payload keys: title, body, icon, $target") for line in lines
    )
    assert not any(" = " in line for line in lines)


def test_one_message_has_one_name_and_no_digits_of_its_id(tmp_path: Path) -> None:
    line = next(ln for ln in timeline(_raw(tmp_path)) if "Push message received" in ln)
    assert "msg-" in line
    assert "17972179" not in line


def test_a_number_is_a_time_only_under_a_key_that_says_so() -> None:
    assert mask_value("sent_timestamp", SENT) == "2026-12-14T02:30:00Z"
    assert mask_value("sample_id", SENT) == "<id>"
    assert mask_value("count", 3) == "3"
    assert mask_value("$target", 7) == "<id>"
    assert dict(flatten({"a": [{"user_id": 5}, "x" * 40]})) == {
        "a[0].user_id": "<id>",
        "a[1]": '"<long>"',
    }
