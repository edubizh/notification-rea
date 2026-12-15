#!/usr/bin/env python3
"""Move line ranges of STATUS.md, unchanged, to the end of docs/status-archive.md.

scripts/status-archive.py "HEADING" FROM-TO [FROM-TO ...]   (run from the repo root)

The board is read whole at every kickoff and its first sections are printed by the SessionStart
hook, so it has to stay short. What it no longer needs moves to the archive and is never
rewritten there. Line numbers are those of STATUS.md as it stands; with several calls, start at
the bottom of the file. Nothing is written unless every line of the old board is in the new
board or among the moved lines.
"""

import sys
from collections import Counter
from pathlib import Path

BOARD = Path("STATUS.md")
ARCHIVE = Path("docs/status-archive.md")
TITLE = (
    "# STATUS archive\n\n"
    "Text moved out of `STATUS.md`, unchanged, by `scripts/status-archive.py`. Nothing here is\n"
    "current: `STATUS.md` is the live board. Each part's heading says where it stood and when it\n"
    "was moved.\n"
)


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    heading = sys.argv[1]
    old = BOARD.read_text().split("\n")
    take: set[int] = set()
    for arg in sys.argv[2:]:
        first, _, last = arg.partition("-")
        lo, hi = int(first), int(last or first)
        if not 1 <= lo <= hi <= len(old):
            print(f"range {arg} is outside the board's {len(old)} lines")
            return 2
        take.update(range(lo, hi + 1))
    moved = [line for n, line in enumerate(old, 1) if n in take]
    kept = [line for n, line in enumerate(old, 1) if n not in take]
    if Counter(old) != Counter(kept) + Counter(moved):
        print("refused: the move would lose or add a line")
        return 1
    archive = ARCHIVE.read_text() if ARCHIVE.exists() else TITLE
    body = "\n".join(moved).strip("\n")
    ARCHIVE.write_text(f"{archive.rstrip()}\n\n## {heading}\n\n{body}\n")
    BOARD.write_text("\n".join(kept))
    size = sum(len(line) + 1 for line in moved)
    print(f"moved {len(moved)} lines, {size} characters; the board has {len(kept)} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
