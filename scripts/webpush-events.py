#!/usr/bin/env python3
"""Read a web-push watch (raw.jsonl of scripts/webpush-watch.mjs) as a timeline, ids replaced.

    scripts/webpush-events.py <raw.jsonl> [--payload]

One line per event Chrome logged: a push received, handed to the service worker and completed, a
notification shown, and each request the worker made. --payload adds every field of each push and
of each request body. The payloads name the test user by id; the id is replaced before anything is
printed (`nrea.webpush`), and the raw file itself stays in workspace/.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from nrea.webpush import timeline


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("raw", type=Path)
    parser.add_argument("--payload", action="store_true")
    args = parser.parse_args()
    for line in timeline(args.raw, payload=args.payload):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
