"""A push on its way to a phone that is off.

Firebase keeps what the server sends to a phone that is off and hands it over when the phone
connects (EV-0126, EV-0134). Until the phone confirms a push, the server sends it again on a fixed
ladder of minutes. What then arrives at once, the phone posts by a rule of its own (EV-0135).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta


def send_times(
    first: datetime, ladder: Sequence[int], arrives: datetime | None, end: datetime
) -> tuple[datetime, ...]:
    """Every send of a push that the server first sent at ``first`` to a phone that is off.

    The server sends it again ``ladder`` minutes after the first send, and the phone's receipt at
    ``arrives`` ends that. A phone that never comes back (``arrives`` is None) gets every repeat
    before ``end``.
    """
    until = end if arrives is None else arrives
    repeats = (first + timedelta(minutes=minutes) for minutes in ladder)
    return (first, *(sent for sent in repeats if sent < until))


def held(due: datetime, others: Sequence[datetime], minutes: float, step: float) -> datetime:
    """When a push that is due at ``due`` goes out, if it keeps its distance from other sends.

    It goes out once no other send is less than ``minutes`` old. Until then it is held ``step``
    minutes and checked again. A send exactly ``minutes`` old no longer holds it, and one that has
    not gone out yet does not hold it either. This is our reading of six evenings of one install
    (EV-0134, EV-0243); the distance of 30 minutes is published (EV-0174).
    """
    at = due
    while any(at - timedelta(minutes=minutes) < sent <= at for sent in others):
        at += timedelta(minutes=step)
    return at


def posts(queues: Sequence[Sequence[datetime]]) -> list[int]:
    """How often the phone posts each notification when all of their sends arrive at once.

    ``queues`` holds each notification's send times, the notifications in the order of their
    first sends. The sends arrive in the order they were sent, and the phone posts one unless the
    one just before it was the same notification. So a notification is posted once for each run
    of its sends.
    """
    arriving = sorted((sent, index) for index, queue in enumerate(queues) for sent in queue)
    counts = [0] * len(queues)
    previous = None
    for _, index in arriving:
        counts[index] += index != previous
        previous = index
    return counts
