#!/usr/bin/env python3
"""Read the harvest rig's hook events (frida-events.jsonl) as a short, scrubbed timeline.

    scripts/harvest-events.py [events file] [--from LINE] [--payload] [--jobs]

Without a file it reads the current run's (workspace/harvest-current). One line per delivery from
Firebase (with the time the server sent it), per notification the app posted, per channel created,
per launcher-icon change and per alarm set. --payload prints every key of each delivery; --jobs
adds WorkManager jobs and the intents the app created.

The payloads hold the trial user's id and a device id. Both are replaced before anything is
printed, so the output can be pasted into notes; the events file itself stays in workspace/.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def scrub(value: object) -> str:
    text = str(value)
    text = re.sub(r"\d{15}_(\d{20,})", lambda m: "<uid>_..." + m.group(1)[-6:], text)
    text = re.sub(r"(?<!\d)\d{15}(?!\d)", "<uid>", text)
    text = re.sub(r"[0-9a-f]{64}", "<device-id>", text)
    return re.sub(r"\b(Africa|America|Asia|Australia|Europe|Pacific)/[A-Za-z_/]+", "<zone>", text)


def when(ms: object) -> str:
    try:
        sent = datetime.fromtimestamp(int(str(ms)) / 1000, tz=UTC)
    except ValueError:
        return str(ms)
    return f"{sent.astimezone():%m-%d %H:%M:%S} local ({sent:%H:%M:%S} GMT)"


def delivery(extras: dict[str, str], payload: bool) -> list[str]:
    track = json.loads(extras.get("track", "{}"))
    retries = sorted({v.get("retry_count") for v in track.values() if isinstance(v, dict)})
    lines = [
        f"DELIVERY type={extras.get('type')} sent {when(extras.get('google.sent_time'))}"
        f" id={scrub(extras.get('notification_id'))} retry_count={retries}"
        f" resend_index={extras.get('resend_index')} timezone={scrub(extras.get('timezone'))}",
    ]
    if extras.get("title") or extras.get("body"):
        lines.append(f"    words: {extras.get('title')!r} / {extras.get('body')!r}")
    if payload:
        lines += [f"    {key} = {scrub(extras[key])}" for key in sorted(extras)]
    return lines


def describe(event: dict, payload: bool, jobs: bool) -> list[str]:
    hook, extras = event.get("hook"), event.get("extras")
    if hook == "fcm-broadcast" and isinstance(extras, dict):
        return delivery(extras, payload)
    if hook == "notify" and isinstance(extras, dict):
        return [
            f"POST tag={event.get('tag')} id={event.get('id')} channel={event.get('channel')}"
            f" title={extras.get('android.title')!r} text={extras.get('android.text')!r}"
        ]
    if hook == "channel":
        sound, importance = event.get("sound"), event.get("importance")
        return [f"CHANNEL {event.get('id')} sound={sound} importance={importance}"]
    if hook == "component":
        enabled = event.get("batch") or event.get("name")
        return [f"ICON enabled={enabled} disabled={event.get('disabled')}"]
    if hook == "alarm":
        return [f"ALARM {event.get('method')} for {when(event.get('triggerAtMs'))}"]
    if "runner" in event and event["runner"] != "spawn-passed":
        return [
            f"runner {event['runner']} pid={event.get('pid')} {event.get('reason', '')}".rstrip()
        ]
    if jobs and hook == "job":
        return [f"job {event.get('id')} delay {int(event.get('minLatencyMs', 0)) // 1000} s"]
    if jobs and hook == "pending-intent":
        return [
            f"intent {event.get('method')}: {scrub(i.get('uri'))[:600]}"
            for i in event.get("intents", [])
        ]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("events", nargs="?", help="frida-events.jsonl (default: the current run's)")
    parser.add_argument("--from", dest="start", type=int, default=1, help="first line to read")
    parser.add_argument("--payload", action="store_true", help="every key of each delivery")
    parser.add_argument("--jobs", action="store_true", help="also jobs and created intents")
    args = parser.parse_args()

    if args.events:
        path = Path(args.events)
    else:
        pointer = ROOT / "workspace" / "harvest-current"
        if not pointer.is_file():
            print(
                "no events file given and no run recorded in workspace/harvest-current",
                file=sys.stderr,
            )
            return 1
        path = ROOT / pointer.read_text().strip() / "frida-events.jsonl"

    counts: dict[str, int] = {}
    number = 0
    with path.open() as handle:
        for number, line in enumerate(handle, 1):
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind = event.get("hook") or f"runner:{event.get('runner')}"
            counts[kind] = counts.get(kind, 0) + 1
            if number < args.start:
                continue
            for text in describe(event, args.payload, args.jobs):
                print(f"{number:>5} {event.get('host_time', '')[5:19]} {text}")
    print(
        f"{number} lines; in the whole file: "
        + ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
