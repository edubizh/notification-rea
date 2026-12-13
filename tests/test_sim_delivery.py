"""A phone that is off, the server's repeats, what arrives at once, and a contact that is no lesson.

These are the parts of the engine that came from the real sends to one install (Q-055): Firebase
keeps what the server sends to a phone that is off, the server sends each push again until the
phone confirms it, and the phone posts what arrives at once by a rule of its own.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest

from nrea.sim.delivery import posts, send_times
from nrea.sim.engine import simulate
from nrea.sim.model import Event, RuleSet, Scenario

from .test_sim_engine import PARAMS, REMINDER, STREAK_SAVER, scenario

LADDER = [5, 16, 17, 32, 80]

ICON: dict[str, Any] = {
    "id": "R-ICON",
    "emits": "N-APP-ICON-STREAK",
    "surface": "app_icon",
    "decided_by": "client",
    "at": {"daily_at": "12:00"},
    "when": {},
    "confidence": "confirmed",
    "evidence": ["EV-0102"],
}

COPY: dict[str, Any] = {
    "id": "R-COPY",
    "emits": "N-PRACTICE-REMINDER",
    "surface": "push",
    "decided_by": "server",
    "at": {"follows": {"rules": ["R-REMINDER"], "minutes": 60}},
    "when": {},
    "confidence": "inferred",
    "evidence": ["EV-0129"],
}


def ruleset(*rule_docs: dict[str, Any], ladder: Any = None, **params: Any) -> RuleSet:
    doc: dict[str, Any] = {
        "version": 1,
        "params": {**PARAMS, **params},
        "rules": list(rule_docs),
    }
    if ladder is not None:
        doc["delivery"] = {"resend_minutes": ladder}
    return RuleSet.from_dict(doc)


def at(day: int, clock: str) -> datetime:
    return datetime.fromisoformat(f"2026-01-{5 + day:02d}T{clock}")


def span(first: tuple[int, str], last: tuple[int, str] | None = None) -> dict[str, Any]:
    doc: dict[str, Any] = {"from": {"day": first[0], "at": first[1]}}
    if last is not None:
        doc["to"] = {"day": last[0], "at": last[1]}
    return doc


def one_lesson(days: int = 3, **more: Any) -> Scenario:
    """A lesson at 10:00 on day 0, so the reminder of these tests is due at 10:00 on day 1."""
    return scenario([{"day": 0, "at": "10:00"}], days=days, **more)


def reminders(events: list[Event]) -> list[Event]:
    return [e for e in events if e.rule == "R-REMINDER"]


# --- the scenario's spans --------------------------------------------------------------------


def test_a_scenario_knows_when_its_phone_is_off() -> None:
    user = one_lesson(phone_off=[span((1, "08:00"), (1, "20:00"))])
    assert not user.is_off(at(1, "07:59"))
    assert user.is_off(at(1, "08:00"))
    assert user.is_off(at(1, "19:59"))
    assert not user.is_off(at(1, "20:00"))


def test_a_span_without_an_end_lasts_to_the_end_of_the_scenario() -> None:
    user = one_lesson(phone_off=[span((1, "08:00"))])
    assert user.is_off(at(2, "23:59"))
    assert user.back_on(at(1, "09:00")) is None


def test_a_phone_that_is_off_is_back_on_at_the_end_of_its_span() -> None:
    user = one_lesson(phone_off=[span((1, "08:00"), (1, "20:00"))])
    assert user.back_on(at(1, "09:00")) == at(1, "20:00")


@pytest.mark.parametrize(
    ("off", "message"),
    [
        ([span((0, "09:30"), (0, "10:30"))], "lesson"),
        ([span((1, "08:00"), (1, "07:00"))], "ends before"),
        ([span((1, "08:00"), (1, "12:00")), span((1, "11:00"), (1, "13:00"))], "overlap"),
    ],
)
def test_a_span_that_cannot_be_is_refused(off: list[dict[str, Any]], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        one_lesson(phone_off=off)


def test_a_contact_while_the_phone_is_off_is_refused() -> None:
    with pytest.raises(ValueError, match="contact"):
        one_lesson(
            phone_off=[span((1, "08:00"), (1, "20:00"))], contacts=[{"day": 1, "at": "09:00"}]
        )


# --- a push to a phone that is off -------------------------------------------------------------


def test_a_push_to_a_phone_that_is_on_has_no_delivery_of_its_own() -> None:
    (first, *_) = reminders(simulate(one_lesson(), ruleset(REMINDER, ladder=LADDER)))
    assert first.at == at(1, "10:00")
    assert first.delivery is None
    assert first.reaches == at(1, "10:00")


def test_a_push_to_a_phone_that_is_off_arrives_when_the_phone_is_back() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "08:00"), (1, "20:00"))])
    (reminder,) = reminders(simulate(user, ruleset(REMINDER, ladder=LADDER)))
    assert reminder.at == at(1, "10:00")  # the server's first send
    assert reminder.delivery is not None
    assert reminder.delivery.arrived == at(1, "20:00")
    assert reminder.reaches == at(1, "20:00")


def test_the_server_sends_it_six_times_while_the_phone_stays_off() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "08:00"), (1, "20:00"))])
    (reminder,) = reminders(simulate(user, ruleset(REMINDER, ladder=LADDER)))
    assert reminder.delivery is not None
    assert reminder.delivery.sends == 6
    assert reminder.delivery.posts == 1


def test_the_phones_receipt_ends_the_repeats() -> None:
    # Sent at 10:00, again at 10:05, 10:16, 10:17 and 10:32; the phone is back before 11:20.
    user = one_lesson(days=2, phone_off=[span((1, "08:00"), (1, "11:00"))])
    (reminder,) = reminders(simulate(user, ruleset(REMINDER, ladder=LADDER)))
    assert reminder.delivery is not None
    assert reminder.delivery.sends == 5


def test_without_a_ladder_a_push_is_sent_once_and_still_waits() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "08:00"), (1, "20:00"))])
    (reminder,) = reminders(simulate(user, ruleset(REMINDER)))
    assert reminder.delivery is not None
    assert (reminder.delivery.sends, reminder.delivery.arrived) == (1, at(1, "20:00"))


def test_a_repeated_push_lists_the_ladder_as_an_assumption() -> None:
    ladder = {"value": LADDER, "confidence": "observed", "evidence": ["EV-0126"]}
    user = one_lesson(days=2, phone_off=[span((1, "08:00"), (1, "20:00"))])
    rules = ruleset(REMINDER, ladder="$resend_minutes", resend_minutes=ladder)
    (late,) = reminders(simulate(user, rules))
    assert ("resend_minutes", "observed") in late.assumes
    (on_time, *_) = reminders(simulate(one_lesson(), rules))
    assert ("resend_minutes", "observed") not in on_time.assumes


def test_a_push_that_never_arrives_is_sent_six_times_and_posted_never() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "08:00"))])
    (reminder,) = reminders(simulate(user, ruleset(REMINDER, ladder=LADDER)))
    assert reminder.delivery is not None
    assert (reminder.delivery.sends, reminder.delivery.arrived, reminder.delivery.posts) == (
        6,
        None,
        0,
    )
    assert reminder.reaches is None


def test_nothing_the_phone_decides_fires_while_it_is_off() -> None:
    user = one_lesson(phone_off=[span((1, "08:00"), (1, "20:00"))])
    icons = [e.day for e in simulate(user, ruleset(ICON)) if e.rule == "R-ICON"]
    assert icons == [0, 2]


# --- what follows a push -----------------------------------------------------------------------


def test_a_rule_that_follows_a_push_counts_from_its_arrival() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "08:00"), (1, "20:00"))])
    events = simulate(user, ruleset(REMINDER, COPY, ladder=LADDER))
    assert [e.at for e in events if e.rule == "R-COPY"] == [at(1, "21:00")]


def test_a_push_that_never_arrives_is_not_followed() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "08:00"))])
    events = simulate(user, ruleset(REMINDER, COPY, ladder=LADDER))
    assert [e for e in events if e.rule == "R-COPY"] == []


# --- what the phone posts when the queue arrives at once ----------------------------------------


def test_the_sends_of_one_push_arriving_in_a_row_are_posted_once() -> None:
    first = at(1, "10:00")
    assert posts([send_times(first, LADDER, at(1, "20:00"), at(3, "00:00"))]) == [1]


def test_two_pushes_whose_sends_interleave_are_posted_once_for_each_run() -> None:
    # 20:01 20:06 20:17 20:18 20:33 21:21 and 20:03 20:08 20:19 20:20 20:35 21:23:
    # R S R S RR SS R S R S, five runs each.
    back, end = at(2, "09:00"), at(3, "00:00")
    reminder = send_times(at(1, "20:01"), LADDER, back, end)
    saver = send_times(at(1, "20:03"), LADDER, back, end)
    assert posts([reminder, saver]) == [5, 5]


def test_sends_in_the_same_minute_arrive_in_the_order_of_their_first_sends() -> None:
    # 16:59's sixth send and 18:02's fourth both fall on 18:19: A A A A A B B B A B B B.
    back, end = at(2, "09:00"), at(3, "00:00")
    first = send_times(at(1, "16:59"), LADDER, back, end)
    second = send_times(at(1, "18:02"), LADDER, back, end)
    assert posts([first, second]) == [2, 2]


def test_two_pushes_that_arrive_together_are_each_posted_in_the_engine() -> None:
    user = one_lesson(days=3, phone_off=[span((1, "08:00"), (2, "09:00"))])
    late_saver = {**STREAK_SAVER, "at": {"daily_at": "10:02"}}
    events = simulate(user, ruleset(REMINDER, late_saver, ladder=LADDER))
    waited = [e for e in events if e.delivery is not None]
    assert [(e.rule, e.delivery.posts) for e in waited if e.delivery] == [
        ("R-REMINDER", 5),
        ("R-SAVER", 5),
    ]


# --- a contact that is no lesson ---------------------------------------------------------------


def counting_contacts(switch: Any = True) -> dict[str, Any]:
    return {**REMINDER, "at": {"after_last_session_hours": {"hours": 24, "contacts": switch}}}


def reminded(user: Scenario, rules: RuleSet) -> list[tuple[int, str]]:
    return [(e.day, f"{e.at:%H:%M}") for e in reminders(simulate(user, rules))]


def test_a_contact_moves_the_reminder_when_the_rule_counts_contacts() -> None:
    user = one_lesson(days=4, contacts=[{"day": 1, "at": "20:01"}])
    moved = [(1, "10:00"), (2, "20:01"), (3, "20:01")]
    assert reminded(user, ruleset(counting_contacts())) == moved


def test_a_contact_changes_nothing_for_a_rule_that_counts_from_sessions_alone() -> None:
    user = one_lesson(days=4, contacts=[{"day": 1, "at": "20:01"}])
    assert reminded(user, ruleset(REMINDER)) == [(1, "10:00"), (2, "10:00"), (3, "10:00")]


def test_the_switch_is_a_parameter_and_only_a_moved_reminder_assumes_it() -> None:
    switch = {"value": True, "confidence": "inferred", "evidence": ["EV-0134"]}
    rules = ruleset(counting_contacts("$contact_moves_reminder"), contact_moves_reminder=switch)
    user = one_lesson(days=3, contacts=[{"day": 1, "at": "20:01"}])
    first, moved = reminders(simulate(user, rules))
    assert ("contact_moves_reminder", "inferred") not in first.assumes
    assert ("contact_moves_reminder", "inferred") in moved.assumes


def test_with_the_switch_off_the_contact_is_ignored() -> None:
    switch = {"value": False, "confidence": "inferred", "evidence": ["EV-0134"]}
    rules = ruleset(counting_contacts("$contact_moves_reminder"), contact_moves_reminder=switch)
    user = one_lesson(days=3, contacts=[{"day": 1, "at": "20:01"}])
    assert [f"{e.at:%H:%M}" for e in reminders(simulate(user, rules))] == ["10:00", "10:00"]


def test_a_contact_is_not_an_active_day() -> None:
    # The stop still counts from the last lesson: five days, as the test rules have it.
    user = one_lesson(days=9, contacts=[{"day": 3, "at": "20:01"}])
    days = [e.day for e in reminders(simulate(user, ruleset(counting_contacts())))]
    assert days == [1, 2, 3, 4]


def test_the_timeline_shows_the_phone_going_off_and_on_and_the_contact() -> None:
    user = one_lesson(
        days=3, phone_off=[span((1, "08:00"), (1, "20:00"))], contacts=[{"day": 1, "at": "20:01"}]
    )
    shown = [(e.day, f"{e.at:%H:%M}", e.emits) for e in simulate(user, ruleset()) if e.day == 1]
    assert shown == [(1, "08:00", "phone off"), (1, "20:00", "phone on"), (1, "20:01", "contact")]


# --- a phone that is on and has no network (a clock run, Q-050) -------------------------------


def icons(events: list[Event]) -> list[tuple[int, str]]:
    return [(e.day, f"{e.at:%H:%M}") for e in events if e.rule == "R-ICON"]


def test_a_phone_without_a_network_still_decides_for_itself() -> None:
    rules = ruleset(ICON, ladder=LADDER)
    cut_off = one_lesson(no_network=[span((1, "08:00"), (1, "20:00"))])
    assert (1, "12:00") in icons(simulate(cut_off, rules))
    # ... which a phone that is off does not
    switched_off = one_lesson(phone_off=[span((1, "08:00"), (1, "20:00"))])
    assert (1, "12:00") not in icons(simulate(switched_off, rules))


def test_a_push_to_a_phone_without_a_network_waits_for_the_network() -> None:
    user = one_lesson(no_network=[span((1, "08:00"), (1, "20:00"))])
    (first, *_) = reminders(simulate(user, ruleset(REMINDER, ladder=LADDER)))
    assert first.at == at(1, "10:00")
    assert first.delivery is not None
    assert first.delivery.arrived == at(1, "20:00")
    assert first.delivery.sends == 6


def test_a_phone_that_never_gets_its_network_back_never_gets_the_push() -> None:
    user = one_lesson(no_network=[span((1, "08:00"))])
    (first, *_) = reminders(simulate(user, ruleset(REMINDER, ladder=LADDER)))
    assert first.delivery is not None and first.delivery.arrived is None


def test_a_push_waits_through_a_span_off_that_follows_one_without_a_network() -> None:
    user = one_lesson(
        no_network=[span((1, "08:00"), (1, "12:00"))], phone_off=[span((1, "12:00"), (1, "20:00"))]
    )
    assert user.back_on(at(1, "10:00")) == at(1, "20:00")


def test_what_the_phone_itself_posts_does_not_wait_for_a_network() -> None:
    own = {**ICON, "id": "R-OWN", "emits": "N-PRACTICE-REMINDER", "surface": "push"}
    user = one_lesson(no_network=[span((1, "08:00"), (1, "20:00"))])
    posted = [e for e in simulate(user, ruleset(own, ladder=LADDER)) if e.rule == "R-OWN"]
    assert [(e.day, f"{e.at:%H:%M}", e.delivery) for e in posted][:2] == [
        (0, "12:00", None),
        (1, "12:00", None),
    ]


@pytest.mark.parametrize(
    ("more", "message"),
    [
        ({"contacts": [{"day": 1, "at": "09:00"}]}, "contact"),
        ({"phone_off": [span((1, "10:00"), (1, "22:00"))]}, "overlap"),
        ({"no_network": [span((1, "08:00"), (1, "07:00"))]}, "ends before"),
    ],
)
def test_a_span_without_a_network_that_cannot_be_is_refused(
    more: dict[str, Any], message: str
) -> None:
    doc = {"no_network": [span((1, "08:00"), (1, "20:00"))], **more}
    with pytest.raises(ValueError, match=message):
        one_lesson(**doc)


def test_the_timeline_shows_the_network_going_and_coming_back() -> None:
    user = one_lesson(days=3, no_network=[span((1, "08:00"), (1, "20:00"))])
    shown = [(e.day, f"{e.at:%H:%M}", e.emits) for e in simulate(user, ruleset()) if e.day == 1]
    assert shown == [(1, "08:00", "network off"), (1, "20:00", "network on")]


def test_a_phone_powered_off_without_a_network_does_not_get_it_back() -> None:
    # The span without a network ends where the phone goes off: nothing comes back at that
    # minute. The network is there again when the phone is.
    user = one_lesson(
        days=3,
        no_network=[span((1, "08:00"), (1, "12:00"))],
        phone_off=[span((1, "12:00"), (1, "20:00"))],
    )
    shown = [(e.day, f"{e.at:%H:%M}", e.emits) for e in simulate(user, ruleset()) if e.day == 1]
    assert shown == [
        (1, "08:00", "network off"),
        (1, "12:00", "phone off"),
        (1, "20:00", "phone on"),
    ]
