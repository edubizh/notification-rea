# nrea-guard: allow-content  (fixtures intentionally contain fake secrets)
from __future__ import annotations

import base64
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


def _own_response(content: dict[str, object]) -> dict[str, object]:
    request = {
        "method": "POST",
        "url": "https://android-api-cf.duolingo.com/2017-06-30/batch",
        "headers": [],
        "queryString": [],
        "cookies": [],
    }
    response = {"status": 200, "headers": [], "cookies": [], "content": content}
    return {"log": {"entries": [{"request": request, "response": response}]}}


def test_a_base64_body_is_dropped_and_the_entry_stays_a_valid_har() -> None:
    # 2026-12-25: the walk's capture held 144 media bodies. Each kept `encoding: base64` beside
    # the placeholder, which is not base64, and rea refused the whole file.
    payload = base64.b64encode(b"\x00\x00\x00\x18ftypmp42 moving pictures").decode()
    har = _own_response(
        {"mimeType": "video/mp4", "size": 33, "encoding": "base64", "text": payload}
    )
    sanitizer = Sanitizer()
    out = sanitizer.har(har)
    content = out["log"]["entries"][0]["response"]["content"]
    assert payload not in json.dumps(out)
    assert content["text"] == ""
    assert "encoding" not in content  # nothing is left for a reader to decode
    assert content["mimeType"] == "video/mp4" and content["size"] == 33
    assert "base64" in content["comment"]
    assert sanitizer.count == 1


def test_json_inside_a_json_string_is_sanitized_as_json() -> None:
    # 2026-12-25: a /batch answer carries each inner answer as a string of JSON. Read as plain
    # text, the user's id became a bare [ID1] in the place of a number, so the inner JSON no
    # longer parsed, and a key that marks a secret was not looked at.
    inner = {"id": 987654321, "username": "eli_test_user", "authToken": "opaque", "streak": 3}
    outer = {"responses": [{"status": 200, "body": json.dumps(inner)}], "note": "[draft] 12"}
    har = _own_response({"mimeType": "application/json", "text": json.dumps(outer)})
    out = Sanitizer(["987654321", "eli_test_user"]).har(har)
    body = json.loads(out["log"]["entries"][0]["response"]["content"]["text"])
    assert json.loads(body["responses"][0]["body"]) == {
        "id": "[ID1]",
        "username": "[ID0]",
        "authToken": REDACTED,
        "streak": 3,
    }
    assert body["note"] == "[draft] 12"  # a string that only starts like JSON stays as it is


def test_a_boolean_under_a_sensitive_key_is_kept() -> None:
    # 2026-12-25: the email switches of a user and the tracker's session_end_* flags came out
    # as placeholders. A boolean holds no identifier, whatever its key.
    value = {
        "emailPromotion": True,
        "emailWeeklyReport": False,
        "session_end_shown": False,
        "sessionId": "abc",
        "phone": 5551234,
    }
    assert Sanitizer().json_value(value) == {
        "emailPromotion": True,
        "emailWeeklyReport": False,
        "session_end_shown": False,
        "sessionId": REDACTED,
        "phone": REDACTED,
    }


def test_a_literal_used_as_a_key_is_replaced() -> None:
    # A map keyed by the user's id would carry the id past every check of the values.
    out = Sanitizer(["987654321"]).json_value({"users": {"987654321": {"streak": 1}}})
    assert out == {"users": {"[ID0]": {"streak": 1}}}


def test_text_patterns() -> None:
    s = Sanitizer()
    assert s.text(f"token {FAKE_JWT} end") == f"token {REDACTED} end"
    assert REDACTED in s.text("mail me at a.b@c-d.org please")
    assert s.json_value({"nested": {"fcm_token": "x", "keep": 1}}) == {
        "nested": {"fcm_token": REDACTED, "keep": 1}
    }
