"""Redact secrets and personal identifiers from HAR captures.

Raw captures stay in gitignored ``workspace/``. Run this before quoting anything from a capture,
and before handing a capture to an agent whose output may be committed. The output is still
*not* meant to be committed whole; only short excerpts go into evidence/ or findings/.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

REDACTED = "[REDACTED]"

SENSITIVE_HEADER_NAMES = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "cookie",
        "set-cookie",
        "x-csrf-token",
        "x-api-key",
        "x-amz-security-token",
    }
)
# Substrings that mark a header / query param / JSON key as sensitive.
SENSITIVE_KEY_PARTS = (
    "token",
    "auth",
    "session",
    "jwt",
    "password",
    "passwd",
    "secret",
    "cookie",
    "csrf",
    "email",
    "phone",
    "registration_id",
    "device_id",
    "deviceid",
    "advertising",
    "idfa",
    "gaid",
    "push_id",
    "pushid",
    "fcm",
    "apns",
    "endpoint",
    "p256dh",
)

# The capture is read for what the product's own servers are asked and answer. A request to any
# other host (analytics, ads, push services) keeps its names and loses every value: third parties
# are sent cookie-derived ids under names no list can keep up with.
FIRST_PARTY_DOMAINS = ("duolingo.com", "duolingo.cn")


def is_first_party(url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in FIRST_PARTY_DOMAINS)


_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")
_BEARER = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{16,}")
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_FCM_TOKEN = re.compile(r"\b[A-Za-z0-9_-]{20,}:APA91b[A-Za-z0-9_-]{60,}\b")


def is_sensitive_key(name: str) -> bool:
    lowered = name.lower()
    return lowered in SENSITIVE_HEADER_NAMES or any(p in lowered for p in SENSITIVE_KEY_PARTS)


def _embedded_json(text: str) -> dict[str, Any] | list[Any] | None:
    """The value of a string that is itself a JSON object or array, else None.

    A ``/batch`` answer carries each inner answer that way. Replaced as plain text, a numeric id
    leaves a bare placeholder where a number stood, and the inner JSON no longer parses.
    """
    if text.lstrip()[:1] not in ("{", "["):
        return None
    try:
        parsed = json.loads(text)
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict | list) else None


class Sanitizer:
    """Stateful redactor; ``literals`` are exact values (user id, username) replaced everywhere."""

    def __init__(self, literals: Iterable[str] = ()) -> None:
        # Longest first so "12345678" is replaced before "1234".
        self.literals = sorted({lit for lit in literals if lit}, key=len, reverse=True)
        self.count = 0

    def text(self, value: str) -> str:
        out = value
        for i, literal in enumerate(self.literals):
            if literal in out:
                self.count += out.count(literal)
                out = out.replace(literal, f"[ID{i}]")
        for pattern in (_JWT, _BEARER, _FCM_TOKEN, _EMAIL):
            out, n = pattern.subn(REDACTED, out)
            self.count += n
        return out

    def json_value(self, value: Any, key: str | None = None) -> Any:
        if isinstance(value, bool):
            return value  # a switch holds no identifier, whatever its key is called
        if key is not None and is_sensitive_key(key) and value not in (None, "", [], {}):
            self.count += 1
            return REDACTED
        if isinstance(value, dict):
            return {self.text(k): self.json_value(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [self.json_value(v) for v in value]
        if isinstance(value, str):
            embedded = _embedded_json(value)
            if embedded is not None:
                return json.dumps(self.json_value(embedded), ensure_ascii=False)
            return self.text(value)
        if isinstance(value, int | float) and not isinstance(value, bool):
            as_text = str(value)
            if as_text in self.literals:
                self.count += 1
                return f"[ID{self.literals.index(as_text)}]"
        return value

    def body(self, text: str) -> str:
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError):
            return self.text(text)
        return json.dumps(self.json_value(parsed), ensure_ascii=False)

    def url(self, url: str) -> str:
        parts = urlsplit(url)
        query = [
            (k, REDACTED if is_sensitive_key(k) else self.text(v))
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
        ]
        return self.text(urlunsplit(parts._replace(query=urlencode(query, safe="[]"))))

    def shape(self, value: Any) -> Any:
        """A JSON value with its keys and structure kept and every scalar redacted."""
        if isinstance(value, dict):
            return {k: self.shape(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.shape(v) for v in value]
        if value in (None, "", True, False):
            return value
        self.count += 1
        return REDACTED

    def shape_body(self, text: str) -> str:
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError):
            parsed = None
        if not isinstance(parsed, dict | list):
            self.count += 1
            return REDACTED
        return json.dumps(self.shape(parsed), ensure_ascii=False)

    def shape_url(self, url: str) -> str:
        parts = urlsplit(url)
        query = [(k, REDACTED) for k, _ in parse_qsl(parts.query, keep_blank_values=True)]
        self.count += len(query)
        return self.text(urlunsplit(parts._replace(query=urlencode(query, safe="[]"))))

    def name_values(
        self, items: list[dict[str, Any]], *, all_values: bool = False
    ) -> list[dict[str, Any]]:
        out = []
        for item in items:
            clean = dict(item)
            name = str(item.get("name", ""))
            if "value" in clean:
                if all_values or is_sensitive_key(name):
                    self.count += 1
                    clean["value"] = REDACTED
                else:
                    clean["value"] = self.text(str(clean["value"]))
            out.append(clean)
        return out

    def har(self, har: dict[str, Any]) -> dict[str, Any]:
        log = dict(har.get("log", {}))
        entries = []
        for raw in log.get("entries", []):
            entry = dict(raw)
            entry.pop("serverIPAddress", None)
            entry.pop("connection", None)
            req = dict(entry.get("request", {}))
            ours = is_first_party(str(req.get("url", "")))
            body = self.body if ours else self.shape_body
            req["url"] = (self.url if ours else self.shape_url)(str(req.get("url", "")))
            req["headers"] = self.name_values(req.get("headers", []))
            req["queryString"] = self.name_values(req.get("queryString", []), all_values=not ours)
            req["cookies"] = [{**c, "value": REDACTED} for c in req.get("cookies", [])]
            if isinstance(req.get("postData"), dict):
                post = dict(req["postData"])
                if isinstance(post.get("text"), str):
                    post["text"] = body(post["text"])
                if isinstance(post.get("params"), list):
                    post["params"] = self.name_values(post["params"], all_values=not ours)
                req["postData"] = post
            res = dict(entry.get("response", {}))
            res["headers"] = self.name_values(res.get("headers", []))
            res["cookies"] = [{**c, "value": REDACTED} for c in res.get("cookies", [])]
            if res.get("redirectURL"):
                res["redirectURL"] = self.url(str(res["redirectURL"]))
            if isinstance(res.get("content"), dict) and isinstance(res["content"].get("text"), str):
                content = dict(res["content"])
                if content.get("encoding") == "base64":
                    # Media, or bytes that no pattern can read: the body goes, and with it the
                    # claim that the text is base64, which a placeholder is not.
                    del content["encoding"]
                    content["text"] = ""
                    content["comment"] = "body removed by nrea sanitize-har (it was base64)"
                    self.count += 1
                else:
                    content["text"] = body(content["text"])
                res["content"] = content
            entry["request"], entry["response"] = req, res
            entries.append(entry)
        log["entries"] = entries
        return {**har, "log": log}


def sanitize_har_file(src: Path, dst: Path, literals: Iterable[str] = ()) -> int:
    """Sanitize ``src`` into ``dst``; returns the number of redactions made."""
    sanitizer = Sanitizer(literals)
    data = json.loads(src.read_text(encoding="utf-8"))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(sanitizer.har(data), indent=1, ensure_ascii=False), encoding="utf-8")
    return sanitizer.count
