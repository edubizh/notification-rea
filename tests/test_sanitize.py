# nrea-guard: allow-content  (fixtures intentionally contain fake secrets)
from __future__ import annotations

import json
from pathlib import Path

from nrea.sanitize import REDACTED, Sanitizer, sanitize_har_file

FAKE_JWT = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.c2lnbmF0dXJlc2lnbmF0dXJl"


def _har() -> dict[str, object]:
    return {
        "log": {
            "version": "1.2",
            "entries": [
                {
                    "serverIPAddress": "203.0.113.9",
                    "request": {
                        "method": "PATCH",
                        "url": "https://www.duolingo.com/2017-06-30/users/987654321?fields=notify&jwt=abc",
                        "headers": [
                            {"name": "Authorization", "value": f"Bearer {FAKE_JWT}"},
                            {"name": "Accept", "value": "application/json"},
                        ],
                        "queryString": [
                            {"name": "fields", "value": "notify"},
                            {"name": "jwt", "value": "abc"},
                        ],
                        "cookies": [{"name": "jwt_token", "value": FAKE_JWT}],
                        "postData": {
                            "mimeType": "application/json",
                            "text": json.dumps(
                                {
                                    "pushToken": "should-vanish",
                                    "email": "learner@realmail.io",
                                    "notifyTime": 1200,
                                    "username": "eli_test_user",
                                }
                            ),
                        },
                    },
                    "response": {
                        "status": 200,
                        "headers": [{"name": "Set-Cookie", "value": "jwt_token=zzz; Path=/"}],
                        "cookies": [],
                        "content": {
                            "mimeType": "application/json",
                            "text": json.dumps({"id": 987654321, "streak": 12}),
                        },
                    },
                }
            ],
        }
    }


def test_har_sanitization(tmp_path: Path) -> None:
    src, dst = tmp_path / "in.har", tmp_path / "out.har"
    src.write_text(json.dumps(_har()))
    count = sanitize_har_file(src, dst, literals=["987654321", "eli_test_user"])
    out = dst.read_text()
    for secret in (
        FAKE_JWT,
        "should-vanish",
        "learner@realmail.io",
        "987654321",
        "eli_test_user",
        "203.0.113.9",
        "zzz",
    ):
        assert secret not in out, secret
    assert count >= 6
    data = json.loads(out)
    entry = data["log"]["entries"][0]
    assert "notifyTime" in entry["request"]["postData"]["text"]  # behavioural data survives
    assert entry["request"]["headers"][1]["value"] == "application/json"
    assert "jwt=%5BREDACTED%5D" in entry["request"]["url"] or REDACTED in entry["request"]["url"]
    assert "/users/[ID" in entry["request"]["url"]


def test_a_third_party_request_keeps_its_names_and_loses_every_value() -> None:
    # 2026-12-09: a sanitized web capture still held cookie-derived tracker ids (Facebook's fbp,
    # Google's cid and _gid) in the query strings of third-party requests. Their names are not
    # "sensitive" by any list, so everything a third party is sent is reduced to its shape.
    tracker = {
        "request": {
            "method": "POST",
            "url": "https://www.google-analytics.com/g/collect?v=2&cid=1234567890.1700000000&_gid=GA1.2.99",
            "headers": [{"name": "Accept", "value": "*/*"}],
            "queryString": [
                {"name": "v", "value": "2"},
                {"name": "cid", "value": "1234567890.1700000000"},
            ],
            "cookies": [],
            "postData": {
                "mimeType": "application/json",
                "text": json.dumps({"fbp": "fb.1.1700000000.42", "events": [{"n": "PageView"}]}),
                "params": [{"name": "fbp", "value": "fb.1.1700000000.42"}],
            },
        },
        "response": {
            "headers": [],
            "cookies": [],
            "content": {"mimeType": "text/plain", "text": "uid=abc123def456"},
        },
    }
    own = {
        "request": {
            "method": "GET",
            "url": "https://www.duolingo.com/api/1/me/get-messages?candidates=turningNotificationsOn",
            "headers": [],
            "queryString": [{"name": "candidates", "value": "turningNotificationsOn"}],
            "cookies": [],
        },
        "response": {"headers": [], "cookies": [], "content": {"text": '{"messages": []}'}},
    }
    out = Sanitizer().har({"log": {"entries": [tracker, own]}})
    text = json.dumps(out)
    for leaked in ("1234567890.1700000000", "GA1.2.99", "fb.1.1700000000.42", "abc123def456"):
        assert leaked not in text, leaked
    third, first = out["log"]["entries"]
    # what was asked of whom, and with which names, is still there
    assert third["request"]["url"].startswith("https://www.google-analytics.com/g/collect?")
    assert "cid=" in third["request"]["url"] and "_gid=" in third["request"]["url"]
    assert json.loads(third["request"]["postData"]["text"]) == {
        "fbp": REDACTED,
        "events": [{"n": REDACTED}],
    }
    assert third["request"]["postData"]["params"] == [{"name": "fbp", "value": REDACTED}]
    assert third["response"]["content"]["text"] == REDACTED
    # the site's own requests keep their values, as before
    assert "candidates=turningNotificationsOn" in first["request"]["url"]
    assert first["response"]["content"]["text"] == '{"messages": []}'


def test_text_patterns() -> None:
    s = Sanitizer()
    assert s.text(f"token {FAKE_JWT} end") == f"token {REDACTED} end"
    assert REDACTED in s.text("mail me at a.b@c-d.org please")
    assert s.json_value({"nested": {"fcm_token": "x", "keep": 1}}) == {
        "nested": {"fcm_token": REDACTED, "keep": 1}
    }
