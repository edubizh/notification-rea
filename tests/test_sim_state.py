from __future__ import annotations

from datetime import date, datetime, time, timedelta

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from nrea.sim.state import days_inactive, freezes, lifecycle_state, streak

D0 = date(2026, 1, 5)


def day(n: int) -> date:
    return D0 + timedelta(days=n)


def moment(n: int, clock: str = "00:00") -> datetime:
    return datetime.combine(day(n), time.fromisoformat(clock))


def test_streak_counts_consecutive_days_ending_today() -> None:
    assert streak({day(0), day(1), day(2)}, day(2)) == 3


def test_streak_is_still_alive_the_day_after_the_last_lesson() -> None:
    assert streak({day(0), day(1), day(2)}, day(3)) == 3


def test_streak_is_lost_after_a_full_missed_day() -> None:
    assert streak({day(0), day(1), day(2)}, day(4)) == 0


def test_streak_ignores_days_before_a_gap() -> None:
    assert streak({day(0), day(1), day(3), day(4)}, day(4)) == 2


def test_a_frozen_day_keeps_the_streak_alive_and_adds_nothing_to_it() -> None:
    lessons = {day(0), day(1)}
    assert streak(lessons, day(3), frozen_days={day(2)}) == 2
    assert streak(lessons, day(4), frozen_days={day(2), day(3)}) == 2
    assert streak(lessons, day(4), frozen_days={day(2)}) == 0


def test_a_frozen_day_counts_only_once_it_is_over() -> None:
    assert streak({day(0)}, day(1), frozen_days={day(1)}) == 1
    assert streak({day(0)}, day(2), frozen_days={day(2)}) == 0


def test_a_missed_day_uses_a_freeze_while_the_streak_is_alive() -> None:
    ledger = freezes({day(0), day(1)}, awards=(), start=1, last=day(5))
    assert ledger.frozen == {day(2)}  # day 3 is missed with none left: the streak ends


def test_each_freeze_covers_one_more_missed_day() -> None:
    assert freezes({day(0)}, awards=(), start=2, last=day(5)).frozen == {day(1), day(2)}


def test_without_a_freeze_no_day_is_frozen() -> None:
    assert freezes({day(0)}, awards=(), start=0, last=day(5)).frozen == frozenset()


def test_no_freeze_is_used_before_the_first_lesson() -> None:
    ledger = freezes({day(3)}, awards=(), start=2, last=day(3))
    assert ledger.frozen == frozenset()
    assert ledger.held(moment(4)) == 2


def test_no_freeze_is_used_once_the_streak_has_ended() -> None:
    # Day 1 is missed with no freeze, so the streak ends. The freeze given on day 3 waits.
    ledger = freezes({day(0)}, awards=(moment(3, "10:00"),), start=0, last=day(8))
    assert ledger.frozen == frozenset()
    assert ledger.held(moment(8, "23:59")) == 1


def test_an_award_adds_a_freeze_that_a_later_missed_day_uses() -> None:
    ledger = freezes({day(0), day(1)}, awards=(moment(1, "08:00"),), start=0, last=day(4))
    assert ledger.frozen == {day(2)}
    assert ledger.held(moment(1, "07:59")) == 0
    assert ledger.held(moment(1, "08:00")) == 1
    assert ledger.held(moment(3)) == 0  # used up at the end of day 2


def test_the_count_held_drops_at_midnight_after_each_covered_day() -> None:
    ledger = freezes({day(0)}, awards=(), start=2, last=day(4))
    assert ledger.held(moment(1, "23:59")) == 2
    assert ledger.held(moment(2)) == 1
    assert ledger.held(moment(3)) == 0


@settings(max_examples=300, deadline=None)
@given(
    practiced=st.lists(st.booleans(), min_size=1, max_size=40),
    start=st.integers(0, 2),
    award_days=st.lists(st.integers(0, 39), max_size=6),
)
def test_the_ledger_never_uses_a_freeze_it_does_not_hold(
    practiced: list[bool], start: int, award_days: list[int]
) -> None:
    lessons = {day(n) for n, did in enumerate(practiced) if did}
    awards = tuple(sorted(moment(n, "08:00") for n in set(award_days) if day(n) in lessons))
    last = day(len(practiced) - 1)
    ledger = freezes(lessons, awards=awards, start=start, last=last)
    covered = lessons | ledger.frozen
    for frozen in ledger.frozen:
        assert frozen not in lessons
        assert frozen - timedelta(days=1) in covered  # only a live streak is kept
    for n in range(len(practiced) + 1):
        assert ledger.held(moment(n)) >= 0
    for n in range(1, len(practiced)):
        missed, before = day(n), day(n - 1)
        if missed not in lessons and before in covered and missed not in ledger.frozen:
            assert ledger.held(moment(n, "23:59")) == 0  # the streak ended for want of one
    assert len(ledger.frozen) <= start + len(awards)


def test_days_inactive_is_zero_on_an_active_day() -> None:
    assert days_inactive({day(0), day(3)}, day(3)) == 0


def test_days_inactive_counts_calendar_days_since_the_last_active_day() -> None:
    assert days_inactive({day(0), day(3)}, day(8)) == 5


@pytest.mark.parametrize(
    ("active", "today", "expected"),
    [
        ({0}, 0, "new"),
        ({0, 1}, 1, "current"),
        ({0, 7}, 7, "current"),  # back after six days away: the day before was at-risk WAU
        ({0, 8}, 8, "reactivated"),  # back after 7 days away (EV-0013); the day before, at-risk MAU
        ({0, 29}, 29, "reactivated"),
        # "last active more than 30 days ago" (EV-0019): exactly 30 days ago is still reactivated,
        # and the day before such a return was the last at-risk MAU day, not a dormant one.
        ({0, 30}, 30, "reactivated"),
        ({0, 31}, 31, "resurrected"),
        ({0}, 1, "at_risk_wau"),
        ({0}, 6, "at_risk_wau"),  # inactive today, active in one of the prior 6 days (EV-0013)
        ({0}, 7, "at_risk_mau"),  # inactive in the past 7 days (EV-0013)
        ({0}, 29, "at_risk_mau"),  # 6 days and 23 more (EV-0013); 7 and 22 in EV-0019
        ({0}, 30, "dormant"),  # "inactive for at least 30 days" (EV-0019)
    ],
)
def test_lifecycle_state_follows_duolingos_growth_model(
    active: set[int], today: int, expected: str
) -> None:
    assert lifecycle_state({day(n) for n in active}, day(today)) == expected


@pytest.mark.parametrize("gap", range(2, 45))
def test_a_return_takes_its_state_from_the_state_of_the_day_before(gap: int) -> None:
    # Duolingo's formulas move a user who was at risk WAU the day before and is active today to
    # current, one who was at risk MAU to reactivated and a dormant one to resurrected, and
    # have no other move for a return (EV-0263). So the day boundaries must leave no seam.
    back = {"at_risk_wau": "current", "at_risk_mau": "reactivated", "dormant": "resurrected"}
    before = lifecycle_state({day(0)}, day(gap - 1))
    assert lifecycle_state({day(0), day(gap)}, day(gap)) == back[before]


def test_the_model_pairs_the_two_accounts_and_parts_from_the_second_on_two_returns() -> None:
    # The second account's bullets, worked through for a user whose last lesson was on day 0
    # (EV-0270, the same page as EV-0013). Inactive: at risk WAU while one of the prior 6 days
    # was active, at risk MAU while one of the 23 before those was, then dormant, as its sums
    # to WAU and MAU give (its dormant bullet says 31 days). Active again: current with another
    # active day in the prior 6, reactivated after 7 to 29 days away, resurrected after 30.
    def inactive(days: int) -> str:
        return "at_risk_wau" if days <= 6 else "at_risk_mau" if days <= 29 else "dormant"

    def back(gap: int) -> str:
        return "current" if gap <= 6 else "reactivated" if gap <= 29 else "resurrected"

    for days in range(1, 45):
        assert lifecycle_state({day(0)}, day(days)) == inactive(days)
    # The returning states are the blog post's, as its formulas need them (EV-0263). So the
    # model parts from the second account for a lesson exactly 7 or 30 days after the last one,
    # and the lifecycle file says so.
    differ = [g for g in range(1, 45) if lifecycle_state({day(0), day(g)}, day(g)) != back(g)]
    assert differ == [7, 30]
