"""What the simulator knows about the user at a given moment, derived from their activity.

The names of the lifecycle states are those of Duolingo's growth model (EV-0019); their day
boundaries are our choice between two published accounts (see AT_RISK_WAU_DAYS). An "active day"
is a calendar day on which the user engaged: the install day, or any day with a lesson. A
"frozen day" is a missed day that a streak freeze covered (EV-0015).
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

# The day boundaries are a choice between two accounts by Duolingo that differ by a day. EV-0013
# (its bullets word for word in EV-0270) has a user at risk WAU when inactive today and active in
# one of the prior 6 days, and at risk MAU when inactive in the past 7 and active in one of the
# 23 before. EV-0019 says "for their first 7 days of inactivity" and "up to 22 days". Both end
# at-risk MAU after day 29, and EV-0019 has a user dormant once "inactive for at least 30 days".
# The model takes the inactive states as EV-0013 defines them, the six days: its own sum,
# "At-risk WAU + DAU = WAU" (EV-0270), gives six for a week of seven that counts today.
AT_RISK_WAU_DAYS = 6
AT_RISK_MAU_DAYS = AT_RISK_WAU_DAYS + 23
# A user who is active again takes their state from the state of the day before, as in the
# formulas of the blog post (EV-0263): current after at-risk WAU, reactivated after at-risk MAU,
# resurrected after dormant. So a lesson up to CURRENT_WITHIN_DAYS days after the last one keeps
# the user current (active in the past week, EV-0019, if that week does not count today), one up
# to RESURRECTED_AFTER_DAYS days after it makes them reactivated, and a later one resurrected
# (last active more than 30 days ago, EV-0019). These are the post's returning states, not
# EV-0013's: by its bullets a lesson exactly 7 days after the last one is reactivated and one
# exactly 30 days after it resurrected. Two tests hold this: no return skips a state, and the
# model parts from EV-0013's buckets on those two days only.
CURRENT_WITHIN_DAYS = AT_RISK_WAU_DAYS + 1
RESURRECTED_AFTER_DAYS = AT_RISK_MAU_DAYS + 1

LIFECYCLE_STATES = (
    "new",
    "current",
    "reactivated",
    "resurrected",
    "at_risk_wau",
    "at_risk_mau",
    "dormant",
)


def streak(active_days: Collection[date], today: date, frozen_days: Collection[date] = ()) -> int:
    """Length of the run of consecutive days that ends today or yesterday, else 0.

    The run is made of active days and frozen days. A frozen day keeps the run going and adds
    nothing to its length (EV-0015). It counts only once it is over, so one on or after today is
    left out.
    """
    days = set(active_days)
    covered = days | {d for d in frozen_days if d < today}
    end = today if today in days else today - timedelta(days=1)
    length = 0
    while end in covered:
        length += end in days
        end -= timedelta(days=1)
    return length


@dataclass(frozen=True)
class Freezes:
    """The streak freezes over a timeline: the missed days they covered, and the count held."""

    frozen: frozenset[date]
    start: int
    changes: tuple[tuple[datetime, int], ...] = ()  # the count from each moment on, in time order

    def held(self, at: datetime) -> int:
        """The count held at ``at``, after every change at or before it."""
        count = self.start
        for moment, after in self.changes:
            if moment > at:
                break
            count = after
        return count


def freezes(
    lesson_days: Collection[date], awards: Sequence[datetime], start: int, last: date
) -> Freezes:
    """The freezes from the first lesson or award to ``last``, a day at a time.

    Each award adds a freeze. A missed day while the streak is alive uses one up at its end and is
    frozen, so the streak lives on; with none left, the streak ends. No freeze is used while there
    is no streak, before the first lesson or after the streak has ended.
    """
    lessons = set(lesson_days)
    ordered = sorted(awards)
    if not lessons and not ordered:
        return Freezes(frozen=frozenset(), start=start)
    day = min([*lessons, *(award.date() for award in ordered)])
    count, alive, given = start, False, 0
    frozen: set[date] = set()
    changes: list[tuple[datetime, int]] = []
    while day <= last:
        while given < len(ordered) and ordered[given].date() == day:
            count += 1
            changes.append((ordered[given], count))
            given += 1
        if day in lessons:
            alive = True
        elif alive and count:
            count -= 1
            frozen.add(day)
            changes.append((datetime.combine(day + timedelta(days=1), time.min), count))
        else:
            alive = False
        day += timedelta(days=1)
    return Freezes(frozen=frozenset(frozen), start=start, changes=tuple(changes))


def missed_after_a_lesson(lesson_days: Collection[date], before: date) -> bool:
    """Whether a day before ``before`` came right after a lesson day without one of its own.

    Such a day is the first a freeze can cover. Without one, no day before ``before`` is frozen,
    whatever the user holds.
    """
    lessons = set(lesson_days)
    return any(
        (missed := lesson + timedelta(days=1)) < before and missed not in lessons
        for lesson in lessons
    )


def days_inactive(active_days: Collection[date], today: date) -> int:
    """Calendar days since the last active day on or before today. 0 on an active day."""
    last = max(d for d in active_days if d <= today)
    return (today - last).days


def lifecycle_state(active_days: Collection[date], today: date) -> str:
    """Duolingo's growth-model state for ``today`` (EV-0019)."""
    earlier = [d for d in active_days if d < today]
    if today in set(active_days):
        if not earlier:
            return "new"
        gap = (today - max(earlier)).days
        if gap <= CURRENT_WITHIN_DAYS:
            return "current"
        # A lesson exactly RESURRECTED_AFTER_DAYS days after the last one still makes the user
        # reactivated: the day before it was the last at-risk MAU day, not a dormant one.
        return "reactivated" if gap <= RESURRECTED_AFTER_DAYS else "resurrected"
    gap = (today - max(earlier)).days
    if gap <= AT_RISK_WAU_DAYS:
        return "at_risk_wau"
    return "at_risk_mau" if gap <= AT_RISK_MAU_DAYS else "dormant"
