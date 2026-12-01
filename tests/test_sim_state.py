from __future__ import annotations

from datetime import date, timedelta

import pytest

from nrea.sim.state import days_inactive, lifecycle_state, streak

D0 = date(2026, 1, 5)


def day(n: int) -> date:
    return D0 + timedelta(days=n)


def test_streak_counts_consecutive_days_ending_today() -> None:
    assert streak({day(0), day(1), day(2)}, day(2)) == 3


def test_streak_is_still_alive_the_day_after_the_last_lesson() -> None:
    assert streak({day(0), day(1), day(2)}, day(3)) == 3


def test_streak_is_lost_after_a_full_missed_day() -> None:
    assert streak({day(0), day(1), day(2)}, day(4)) == 0


def test_streak_ignores_days_before_a_gap() -> None:
    assert streak({day(0), day(1), day(3), day(4)}, day(4)) == 2


def test_days_inactive_is_zero_on_an_active_day() -> None:
    assert days_inactive({day(0), day(3)}, day(3)) == 0


def test_days_inactive_counts_calendar_days_since_the_last_active_day() -> None:
    assert days_inactive({day(0), day(3)}, day(8)) == 5


@pytest.mark.parametrize(
    ("active", "today", "expected"),
    [
        ({0}, 0, "new"),
        ({0, 1}, 1, "current"),
        ({0, 7}, 7, "current"),  # back on the 7th inactive day: still inside the week
        ({0, 8}, 8, "reactivated"),
        ({0, 29}, 29, "reactivated"),
        ({0, 30}, 30, "resurrected"),
        ({0}, 1, "at_risk_wau"),
        ({0}, 7, "at_risk_wau"),  # "their first 7 days of inactivity" (EV-0019)
        ({0}, 8, "at_risk_mau"),
        ({0}, 29, "at_risk_mau"),  # 7 days + "up to 22 further days" (EV-0019)
        ({0}, 30, "dormant"),
    ],
)
def test_lifecycle_state_follows_duolingos_growth_model(
    active: set[int], today: int, expected: str
) -> None:
    assert lifecycle_state({day(n) for n in active}, day(today)) == expected
