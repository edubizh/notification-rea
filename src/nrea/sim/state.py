"""What the simulator knows about the user at a given moment, derived from activity alone.

The lifecycle states are Duolingo's own growth-model states (EV-0019). An "active day" is a
calendar day on which the user engaged: the install day, or any day with a lesson.
"""

from __future__ import annotations

from collections.abc import Collection
from datetime import date, timedelta

# EV-0019: "Inactive learners remain in the At Risk WAU state for their first 7 days of inactivity",
# then At Risk MAU for up to 22 further days, then Dormant.
AT_RISK_WAU_DAYS = 7
AT_RISK_MAU_DAYS = AT_RISK_WAU_DAYS + 22

LIFECYCLE_STATES = (
    "new",
    "current",
    "reactivated",
    "resurrected",
    "at_risk_wau",
    "at_risk_mau",
    "dormant",
)


def streak(active_days: Collection[date], today: date) -> int:
    """Length of the run of consecutive active days that ends today or yesterday, else 0."""
    days = set(active_days)
    end = today if today in days else today - timedelta(days=1)
    length = 0
    while end in days:
        length += 1
        end -= timedelta(days=1)
    return length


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
        if gap <= AT_RISK_WAU_DAYS:
            return "current"
        return "reactivated" if gap <= AT_RISK_MAU_DAYS else "resurrected"
    gap = (today - max(earlier)).days
    if gap <= AT_RISK_WAU_DAYS:
        return "at_risk_wau"
    return "at_risk_mau" if gap <= AT_RISK_MAU_DAYS else "dormant"
