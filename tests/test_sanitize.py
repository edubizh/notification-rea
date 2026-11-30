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


def test_text_patterns() -> None:
    s = Sanitizer()
    assert s.text(f"token {FAKE_JWT} end") == f"token {REDACTED} end"
    assert REDACTED in s.text("mail me at a.b@c-d.org please")
    assert s.json_value({"nested": {"fcm_token": "x", "keep": 1}}) == {
        "nested": {"fcm_token": REDACTED, "keep": 1}
    }
