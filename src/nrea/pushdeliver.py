"""Our own push payloads, handed to the app on the offline emulator (ADR 0005, Q-046).

This builds the script that runs on the device as root: one `am broadcast` to the app's own
Firebase receiver, carrying the extras a real delivery carries (seen on our install: EV-0126,
EV-0134). Nothing goes through Firebase or any server. The script itself refuses a device that is
not in airplane mode; `scripts/clock-run.sh deliver` checks the rest of the offline rule before it
pushes the script, and takes a dump afterwards.

A payload is the data map of a push: string keys and string values. It comes from a file holding
one map, or from a spec file (a list of entries with `type`, `payload` and optional `variants`),
by kind. The install's user id never appears in a tracked file: a payload writes `@UID@` and the
id is read at delivery from a file under workspace/.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path

import yaml

ACTION = "com.google.android.c2dm.intent.RECEIVE"
RECEIVER = "com.duolingo/com.google.firebase.iid.FirebaseInstanceIdReceiver"
TTL = 2419200  # 28 days, the lifetime of every push the install received
UID = "@UID@"
# Firebase's own names: its servers refuse them as data keys, so a real push cannot carry them.
TRANSPORT = ("from", "message_type", "collapse_key")
TRANSPORT_PREFIXES = ("google.", "gcm.")
# A value that is nothing but words in angle brackets is a note of the spec's author, not a value.
PLACEHOLDER = re.compile(r"<[^<>]+>")


class PayloadError(ValueError):
    """The payload cannot be delivered as written."""


def as_strings(payload: Mapping[str, object]) -> dict[str, str]:
    """The payload as Firebase carries it: every value a string, a JSON value as one JSON string."""
    out: dict[str, str] = {}
    for key, value in payload.items():
        if not isinstance(key, str) or not key:
            raise PayloadError(f"a key that is no text: {key!r}")
        if isinstance(value, bool):
            text = "true" if value else "false"
        elif isinstance(value, (int, float, str)):
            text = str(value)
        elif isinstance(value, (dict, list)):
            text = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
        else:
            raise PayloadError(f"the value of {key} is {value!r}: leave the key out instead")
        if "\n" in text or "\r" in text or "\0" in text:
            raise PayloadError(f"the value of {key} has a line break")
        if PLACEHOLDER.fullmatch(text):
            raise PayloadError(
                f"the value of {key} is a placeholder ({text}): write the value itself, "
                "or null in a variant to leave the key out"
            )
        out[key] = text
    return out


def load(path: Path, kind: str | None = None, variant: int | None = None) -> dict[str, str]:
    """One payload from `path`: a file with one map, or a spec list by kind and variant (from 1)."""
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as err:
        raise PayloadError(f"{path.name} does not parse as YAML") from err
    if isinstance(data, dict):
        if kind is not None and str(data.get("type", "default")) != kind:
            raise PayloadError(f"{path.name} holds one payload and its type is not {kind}")
        return as_strings(data)
    if not isinstance(data, list):
        raise PayloadError(f"{path.name} is neither one payload nor a list of specs")
    if kind is None:
        raise PayloadError(f"{path.name} is a spec list: name the kind")
    found = [e for e in data if isinstance(e, dict) and str(e.get("type")) == kind]
    if len(found) != 1:
        raise PayloadError(f"{path.name} has {len(found)} entries of kind {kind}")
    entry = found[0]
    if not isinstance(entry.get("payload"), dict):
        raise PayloadError(f"the entry {kind} in {path.name} has no payload")
    payload = dict(entry["payload"])
    if variant is not None:
        variants = entry.get("variants") or []
        if not 1 <= variant <= len(variants) or not isinstance(variants[variant - 1], dict):
            raise PayloadError(f"{kind} in {path.name} has no variant {variant}")
        change = variants[variant - 1].get("change")
        if not isinstance(change, dict):
            raise PayloadError(f"variant {variant} of {kind} in {path.name} names no change")
        for key, value in change.items():
            if value is None:
                payload.pop(key, None)
            else:
                payload[key] = value
        # The phone shows nothing for a push that repeats the last id (EV-0068). A variant that
        # does not set an id itself gets its own, so that it tests its change and not that rule.
        if "notification_id" in payload and "notification_id" not in change:
            payload["notification_id"] = f"{payload['notification_id']}{variant}"
    return as_strings(payload)


def kinds(path: Path) -> list[tuple[str, int]]:
    """The kinds of a spec list in its order, each with the number of its variants."""
    data = yaml.safe_load(path.read_text())
    if not isinstance(data, list):
        raise PayloadError(f"{path.name} is not a spec list")
    out: list[tuple[str, int]] = []
    for entry in data:
        if not isinstance(entry, dict) or "type" not in entry:
            raise PayloadError(f"{path.name} has an entry without a type")
        kind = str(entry["type"])
        if any(kind == seen for seen, _ in out):
            raise PayloadError(f"{path.name} names {kind} twice")
        out.append((kind, len(entry.get("variants") or [])))
    return out


def quote(word: str) -> str:
    """One word for the device's shell, taken literally."""
    return "'" + word.replace("'", "'\\''") + "'"


def device_script(
    payload: Mapping[str, object],
    *,
    sender: str,
    message_id: str,
    sent_ms: int,
    priority: str = "normal",
    uid: str | None = None,
) -> str:
    """The script that delivers `payload` on the device: a root `am broadcast` to the receiver."""
    data = as_strings(payload)
    for key in data:
        if key in TRANSPORT or key.startswith(TRANSPORT_PREFIXES):
            raise PayloadError(f"{key} is a transport key of Firebase, not data a push can carry")
    if any(UID in value for value in data.values()):
        if not uid:
            raise PayloadError(f"the payload names {UID}: give the file that holds the user's id")
        data = {key: value.replace(UID, uid) for key, value in data.items()}
    extras: list[tuple[str, str, str]] = [
        ("--es", "from", sender),
        ("--es", "google.c.sender.id", sender),
        ("--es", "google.delivered_priority", priority),
        ("--es", "google.message_id", message_id),
        ("--es", "google.original_priority", priority),
        ("--el", "google.sent_time", str(int(sent_ms))),
        ("--ei", "google.ttl", str(TTL)),
    ]
    extras += [("--es", key, data[key]) for key in sorted(data)]
    lines = [
        "#!/system/bin/sh",
        "# One push payload of ours for the offline emulator (ADR 0005). Never run it on a device",
        "# that is online: the app reports each push it receives.",
        '[ "$(cmd connectivity airplane-mode)" = enabled ] || {',
        "  echo 'REFUSED: airplane mode is not on; nothing was delivered.' >&2",
        "  exit 3",
        "}",
        f"am broadcast -a {quote(ACTION)} -n {quote(RECEIVER)} \\",
    ]
    lines += [f"  {flag} {quote(key)} {quote(value)} \\" for flag, key, value in extras]
    lines[-1] = lines[-1].removesuffix(" \\")
    return "\n".join(lines) + "\n"
