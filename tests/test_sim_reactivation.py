"""The come-back push of the thirteenth day (Q-097).

Two accounts on two surfaces each received ONE push of the type ``reactivation``, with the same
words, six days after their stop notice: the browser of the web test account, on the thirteenth
day after the day of its one lesson (EV-0368), and the Android install that allowed
notifications, on the thirteenth day after the day the app last wrote its copy of the user
(EV-0372), each at the time of day its reminders had. That those days are what the count runs
from is our reading. ``R-REACTIVATION-PUSH`` is the rule read from those two pushes:
the reminder's timing, on the one day on which the count of days that ends the practice pushes
reads ``reactivation_after_days``. Both pushes were in hand when the rule was written, so each
match here is a fit and not a test. The tests hold four things:

* the rule and its parameter carry the label inferred and cite both pushes;
* a user who stays away gets the push once, six days after the stop notice, and a lesson or a
  contact before that day starts the count again;
* the rule belongs to the smart-scheduling path alone: no account with a fixed reminder time has
  reached its thirteenth day, so a profile with the switch off gets none;
* on the web test account's own timeline the rule gives the send time of each of the two pushes
  its browser is on record with, as close as the file says.

The Android install's push is held in ``tests/test_sim_replay.py``, beside its other sends.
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
RULES = files.load_ruleset(PATHS)
WEB: dict[str, Any] = yamlio.load(PATHS.sim_rules.parent / "observed" / "web-account-mails.yaml")
RULE = "R-REACTIVATION-PUSH"
REMINDER = "R-PRACTICE-REMINDER"
NOTICE = "R-REMINDER-STOP-NOTICE"


def user(lessons: list[dict[str, Any]], **doc: Any) -> Scenario:
    """A user who does these lessons and is then away, for thirty days from the install."""
    profile = {"push_permission": True, "smart_scheduling": True, **doc.pop("profile", {})}
    return Scenario.from_dict(
        {
            "id": "stays-away",
            "title": "A user who stays away",
            "platform": "android",
            "start": "2026-01-05",
            "days": 30,
            "install_at": "07:50",
            "lessons": lessons,
            "profile": profile,
            **doc,
        }
    )


def fired(events: list[Event], rule: str) -> list[tuple[int, str]]:
    return [(e.day, f"{e.at:%H:%M}") for e in events if e.rule == rule]


ONE_LESSON = [{"day": 0, "at": "08:00"}]


def test_the_rule_is_inferred_and_cites_both_pushes() -> None:
    rule = next(r for r in RULES.rules if r.id == RULE)
    assert rule.emits == "N-COMEBACK-PUSHES"
    assert (rule.surface, rule.decided_by, rule.confidence) == ("push", "server", "inferred")
    assert {"EV-0368", "EV-0372"} <= set(rule.evidence)
    days = RULES.params["reactivation_after_days"]
    assert (days.value, days.confidence, days.setting) == (13, "inferred", False)
    assert {"EV-0368", "EV-0372"} <= set(days.evidence)
    # A fit made after both pushes: the reasoning says so in those words.
    assert "a fit and not a test" in " ".join(rule.reasoning.split())


def test_a_user_who_stays_away_gets_the_push_once_six_days_after_the_notice() -> None:
    events = simulate(user(ONE_LESSON), RULES)
    # At the rule set's 23.5 hours: a reminder on each of the first six days, the notice on the
    # seventh, nothing on the eighth to the twelfth, one come-back push on the thirteenth, and
    # nothing of the three rules on the sixteen days after it.
    assert fired(events, REMINDER) == [(day, "07:30") for day in range(1, 7)]
    assert fired(events, NOTICE) == [(7, "07:30")]
    assert fired(events, RULE) == [(13, "07:30")]
    [push] = [e for e in events if e.rule == RULE]
    assert (push.emits, push.surface, push.confidence) == ("N-COMEBACK-PUSHES", "push", "inferred")
    assumed = {name for name, _ in push.assumes}
    assert {"reactivation_after_days", "reminder_delay_hours"} <= assumed


def test_a_lesson_before_the_thirteenth_day_starts_the_count_again() -> None:
    events = simulate(user([*ONE_LESSON, {"day": 10, "at": "12:00"}]), RULES)
    assert fired(events, NOTICE) == [(7, "07:30"), (17, "11:30")]
    assert fired(events, RULE) == [(23, "11:30")]


def test_a_contact_in_the_pause_starts_the_count_again() -> None:
    # The Android install's case in kind: a contact that was no lesson, in the pause after the
    # first notice and before the thirteenth day of the first count; on the install it came one
    # day before that day (EV-0304, EV-0372), here two. The count runs from the contact, as the
    # count to the notice does (contact_moves_stop).
    events = simulate(user(ONE_LESSON, contacts=[{"day": 11, "at": "10:00"}]), RULES)
    assert fired(events, NOTICE) == [(7, "07:30"), (18, "09:30")]
    assert fired(events, RULE) == [(24, "09:30")]
    [push] = [e for e in events if e.rule == RULE]
    assert {"contact_moves_stop", "contact_moves_reminder"} <= {name for name, _ in push.assumes}


def test_the_rule_needs_the_permission_and_smart_scheduling() -> None:
    # The rule set lists what shows, so a profile with the permission off gets none. And both
    # pushes went to accounts that started with smart scheduling on (EV-0118, EV-0282): no
    # account with a fixed reminder time has reached its thirteenth day, so no rule is built for
    # that path.
    denied = simulate(user(ONE_LESSON, profile={"push_permission": False}), RULES)
    fixed = simulate(user(ONE_LESSON, profile={"smart_scheduling": False}), RULES)
    assert fired(denied, RULE) == []
    assert fired(fixed, RULE) == []
    assert fired(fixed, "R-REMINDER-STOP-NOTICE-FIXED") == [(7, "17:00")]


# --- the web test account's two pushes -----------------------------------------------------------

ACCOUNT = Scenario.from_dict(
    {
        "id": "web-account-pushes",
        "title": "The web test account's first fourteen days by push",
        **{key: WEB[key] for key in ("platform", "start", "days", "install_at", "lessons")},
        "profile": WEB["profile"],
    }
)
LESSON_END = ACCOUNT.lessons[0]


def sent(push: dict[str, Any]) -> datetime:
    """The send time a push's payload names, in the account's zone."""
    day = ACCOUNT.start + timedelta(days=push["day"])
    return datetime.combine(day, datetime.strptime(push["at"], "%H:%M:%S").time())


def test_the_file_holds_the_two_pushes_the_accounts_browser_is_on_record_with() -> None:
    pushes = WEB["pushes"]
    assert [(p["day"], p["at"], p["type"], p["rule"]) for p in pushes] == [
        (1, "21:43:47", "practice", REMINDER),
        (13, "21:43:48", "reactivation", RULE),
    ]
    assert [p["evidence"] for p in pushes] == [["EV-0295"], ["EV-0368"]]
    first, comeback = pushes
    # The first names a send time 23 hours after the end of the one lesson, the second 12 days
    # 23 hours and one second after it: twelve days and one second apart (EV-0295, EV-0368).
    assert sent(first) - LESSON_END == timedelta(hours=23)
    assert sent(comeback) - LESSON_END == timedelta(days=12, hours=23, seconds=1)
    # Six days less a second after the Date of the account's stop mail (EV-0312, EV-0368).
    [stop] = [m for m in WEB["mails"] if m["campaign"] == "passive_aggressive"]
    assert sent(comeback) - sent(stop) == timedelta(days=6) - timedelta(seconds=1)


def test_on_the_web_accounts_timeline_the_rules_give_both_send_times() -> None:
    events = simulate(ACCOUNT, RULES)
    for push in WEB["pushes"]:
        on_day = [e for e in events if e.rule == push["rule"] and e.day == push["day"]]
        assert len(on_day) == 1, push
        allowed = timedelta(seconds=push.get("within_seconds", 1))
        assert abs(on_day[0].at - sent(push)) <= allowed, push
    # One come-back push in the fourteen days, on the thirteenth day after the lesson.
    assert fired(events, RULE) == [(13, "21:43")]
