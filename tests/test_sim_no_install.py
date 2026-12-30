"""The reminders sent to the install that said no, beside the two reminder rules (Q-090, Q-095,
Q-097). The install is the third sign-up walk's, on the second emulator; the install of
``clock-run-no-install`` is another one.

``findings/sim/observed/no-install-sends.yaml`` lists the seven pushes that one install received,
first sent in the four days after its one lesson and read at two reconnects (EV-0363, EV-0365,
EV-0378); what was received is a lower bound on what was sent. Its
notification permission was denied for good, and it had a reminder time of 18:00 with smart
scheduling off (EV-0328, EV-0337). No scenario of the install is in ``scenarios/``: the rule set
lists what a user is shown, and this user was shown nothing. So the tests build the user from the
file, and turn the permission on only to ask each reminder rule for its times. They hold four
things:

* as the install is, the rules show it nothing;
* the fixed-time rule, which is the rule for its settings, disagrees with each of the three
  reminders it received, by two and three quarters to three and a half hours, and nothing of any
  type was first sent near 18:00;
* the 24-hour rule of the other path gives the first reminder and not the two after it;
* by time of day the three lie a quarter of an hour apart for each day between them, which is a
  fit of three sends and no rule.

A disagreement is written into the file, so a rule change that removes one fails here until the
file is brought along.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.engine import simulate
from nrea.sim.model import Event, Scenario

from .conftest import REPO

PATHS = RepoPaths(REPO)
OBSERVED: dict[str, Any] = yamlio.load(
    PATHS.sim_rules.parent / "observed" / "no-install-sends.yaml"
)
RULES = files.load_ruleset(PATHS)
FIXED = "R-PRACTICE-REMINDER-FIXED"
SMART = "R-PRACTICE-REMINDER"
REMINDERS: list[dict[str, Any]] = OBSERVED["reminders"]
OTHERS: list[dict[str, Any]] = OBSERVED["others"]


def user(**profile: Any) -> Scenario:
    """The install as a scenario, with any setting changed that ``profile`` names."""
    return Scenario.from_dict(
        {
            "id": "no-install-sends",
            "title": "The install that said no, from its lesson to its second read",
            **{key: OBSERVED[key] for key in ("platform", "start", "days", "install_at")},
            "lessons": OBSERVED["lessons"],
            "profile": {**OBSERVED["profile"], **profile},
        }
    )


USER = user()


def moment(entry: dict[str, Any]) -> datetime:
    """An entry's day and its time, to the second of Firebase's send time."""
    day = USER.start + timedelta(days=entry["day"])
    return datetime.combine(day, datetime.strptime(entry["at"], "%H:%M:%S").time())


def of_rule(events: list[Event], rule: str) -> dict[int, datetime]:
    return {e.day: e.at for e in events if e.rule == rule}


def test_the_file_counts_what_the_findings_count() -> None:
    # Seven pushes and 37 deliveries: by the net-off of 2026-12-26 a reminder six times and a
    # streak saver once, received live (EV-0363, EV-0365), and at the read of 12-30 five pushes,
    # six copies each (EV-0378).
    sends = [*REMINDERS, *OTHERS]
    assert len(sends) == 7
    assert sum(send["sent"] for send in sends) == 37
    assert [(r["day"], r["at"]) for r in REMINDERS] == [
        (1, "15:15:14"),
        (3, "14:45:14"),
        (4, "14:30:12"),
    ]
    assert sorted((o["day"], o["at"], o["type"]) for o in OTHERS) == [
        (1, "22:18:50", "streak_saver"),
        (2, "20:08:49", "streak_saver"),
        (3, "20:18:49", "streak_saver"),
        (4, "16:30:11", "practice"),
    ]
    assert [o.get("churn_prevention", False) for o in OTHERS] == [False, False, False, True]
    assert all(entry["evidence"] for entry in [*sends, *OBSERVED["not_received"]])
    # The profile is the install's own: denied, a set time of 18:00, smart scheduling off.
    assert USER.profile["push_permission"] is False
    assert (USER.profile["smart_scheduling"], USER.profile["reminder_time"]) == (False, "18:00")


def test_as_the_install_is_the_rules_show_it_nothing() -> None:
    shown = [e for e in simulate(USER, RULES) if e.kind == "notification"]
    assert [e for e in shown if e.surface == "push"] == []


def test_the_fixed_time_rule_disagrees_with_each_reminder_received() -> None:
    # With the permission on, the rule for this profile sends a reminder at the set time on each
    # of the five days after the lesson. The install's three came 2 h 44 min 46 s, 3 h 14 min
    # 46 s and 3 h 29 min 48 s before that minute (EV-0363, EV-0378).
    simulated = of_rule(simulate(user(push_permission=True), RULES), FIXED)
    assert sorted(simulated) == [1, 2, 3, 4, 5]
    assert {f"{at:%H:%M}" for at in simulated.values()} == {"18:00"}
    gaps = [simulated[r["day"]] - moment(r) for r in REMINDERS]
    assert gaps == [
        timedelta(hours=2, minutes=44, seconds=46),
        timedelta(hours=3, minutes=14, seconds=46),
        timedelta(hours=3, minutes=29, seconds=48),
    ]
    for reminder in REMINDERS:
        assert (reminder["rule"], reminder["simulated"]) == (FIXED, "18:00")
        assert reminder["gap"]
    # Nothing of any type was first sent from 17:55 to 18:05 on any day (EV-0378).
    near = [s for s in [*REMINDERS, *OTHERS] if "17:55:00" <= s["at"] <= "18:05:00"]
    assert near == []
    # On the second day the rule has a reminder and none with a send time on that day was
    # received: neither seen nor shown to be missing, since a queue shows what still waited.
    [missing] = OBSERVED["not_received"]
    assert (missing["day"], missing["rule"]) == (2, FIXED)
    assert missing["why"]


def test_the_24_hour_rule_gives_the_first_reminder_and_not_the_two_after_it() -> None:
    # The other path, as the yes install's first reminder was timed: 24 hours after the lesson
    # (EV-0127). It gives this install's first reminder to six seconds (EV-0363), and lies 29 min
    # 54 s and 44 min 56 s after the two that followed (EV-0378).
    smart = user(push_permission=True, smart_scheduling=True, reminder_delay_hours=24)
    simulated = of_rule(simulate(smart, RULES), SMART)
    assert {f"{at:%H:%M:%S}" for at in simulated.values()} == {"15:15:08"}
    gaps = [moment(r) - simulated[r["day"]] for r in REMINDERS]
    assert gaps == [
        timedelta(seconds=6),
        -timedelta(minutes=29, seconds=54),
        -timedelta(minutes=44, seconds=56),
    ]


def test_by_time_of_day_the_reminders_step_a_quarter_of_an_hour_a_day() -> None:
    # 15:15:14, then 14:45:14 two days later and 14:30:12 a day after that: each within three
    # seconds of the first one's time of day less a quarter of an hour for each day between
    # them. Three sends of one install, read after the fact (inferred). The step would put a
    # reminder at 15:00:14 on the second day, and none with a send time on that day was received.
    first = moment(REMINDERS[0])
    step = timedelta(days=1) - timedelta(minutes=15)
    for reminder in REMINDERS:
        expected = first + (reminder["day"] - 1) * step
        assert abs(moment(reminder) - expected) <= timedelta(seconds=3), reminder
    assert f"{first + step:%d %H:%M:%S}" == "27 15:00:14"
    assert OBSERVED["step"] == {
        "minutes_a_day": -15,
        "within_seconds": 3,
        "confidence": "inferred",
        "evidence": ["EV-0363", "EV-0378"],
    }
