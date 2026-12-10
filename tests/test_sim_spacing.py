"""What a week of real sends to one install, and our own payloads, added to the engine (Q-070).

* A push that keeps its distance: it is held some minutes at a time while another send to the
  phone, repeats included, is younger than the distance (EV-0134, EV-0243; the distance EV-0174).
* A silent push: the server sends it once, and it posts nothing when the phone has been off in
  between, because no notification is left to post again (EV-0243, EV-0244).
* One follow-up per tag: the phone's one-hour copy comes after the last of the pushes that share
  a tag, and a later one of them replaces it (EV-0079, EV-0244).
"""

from __future__ import annotations

from typing import Any

import pytest

from nrea.sim.delivery import held
from nrea.sim.engine import simulate
from nrea.sim.model import Event, RuleSet
from nrea.sim.transcript import render

from .test_sim_delivery import COPY, LADDER, at, one_lesson, ruleset, span
from .test_sim_engine import REMINDER, scenario

# A second push of the server's, ten minutes before the reminder of these tests is due.
OTHER: dict[str, Any] = {
    "id": "R-OTHER",
    "emits": "N-PRACTICE-REMINDER",
    "surface": "push",
    "decided_by": "server",
    "at": {"daily_at": "09:50"},
    "when": {"push_permission": True, "lesson_today": False, "inactive_days_min": 1},
    "confidence": "inferred",
    "evidence": ["EV-0134"],
}
SPACED: dict[str, Any] = {
    **REMINDER,
    "spacing": {"rules": ["R-OTHER"], "minutes": 30, "step_minutes": 20},
}


def times(events: list[Event], rule: str) -> list[tuple[int, str]]:
    return [(e.day, f"{e.at:%H:%M}") for e in events if e.rule == rule]


# --- the hold itself ---------------------------------------------------------------------------


def test_a_push_goes_out_when_due_if_no_other_send_is_younger_than_the_distance() -> None:
    assert held(at(1, "20:01"), [at(1, "19:22")], 30, 20) == at(1, "20:01")
    assert held(at(1, "20:01"), [], 30, 20) == at(1, "20:01")


def test_a_push_is_held_a_step_at_a_time_while_another_send_is_too_young() -> None:
    # 19:52 is 9 minutes old at 20:01 and 29 at 20:21.
    assert held(at(1, "20:01"), [at(1, "19:52")], 30, 20) == at(1, "20:41")


def test_a_send_exactly_the_distance_old_does_not_hold() -> None:
    assert held(at(1, "20:01"), [at(1, "19:31")], 30, 20) == at(1, "20:01")


def test_a_send_of_the_same_moment_holds() -> None:
    assert held(at(1, "20:01"), [at(1, "20:01")], 30, 20) == at(1, "20:41")


def test_a_later_send_holds_only_once_it_has_gone_out() -> None:
    # By itself a send after the due time does not hold what was due before it.
    assert held(at(1, "20:01"), [at(1, "20:04")], 30, 20) == at(1, "20:01")
    # 19:49 holds at 20:01; by 20:21 the send of 20:04 is 17 minutes old and holds again.
    assert held(at(1, "20:01"), [at(1, "19:49"), at(1, "20:04")], 30, 20) == at(1, "20:41")


# --- a rule that keeps its distance --------------------------------------------------------------


def test_a_spaced_rule_waits_until_the_other_push_is_half_an_hour_old() -> None:
    events = simulate(one_lesson(), ruleset(OTHER, SPACED))
    assert times(events, "R-REMINDER") == [(1, "10:20"), (2, "10:20")]
    assert times(events, "R-OTHER") == [(1, "09:50"), (2, "09:50")]


def test_without_the_spacing_the_rule_fires_when_due() -> None:
    events = simulate(one_lesson(), ruleset(OTHER, REMINDER))
    assert times(events, "R-REMINDER") == [(1, "10:00"), (2, "10:00")]


def test_the_rule_it_keeps_its_distance_from_runs_first_wherever_it_is_in_the_file() -> None:
    events = simulate(one_lesson(), ruleset(SPACED, OTHER))
    assert times(events, "R-REMINDER") == [(1, "10:20"), (2, "10:20")]


def test_the_repeats_to_a_phone_that_is_off_count_as_sends() -> None:
    # R-OTHER goes out at 09:50, 09:55, 10:06, 10:07, 10:22 and 11:10. The reminder, due at 10:00,
    # finds a send 5, 13 and 18 minutes old at 10:00, 10:20 and 10:40, and 38 minutes old at 11:00.
    user = one_lesson(days=2, phone_off=[span((1, "08:00"))])
    events = simulate(user, ruleset(OTHER, SPACED, ladder=LADDER))
    assert times(events, "R-REMINDER") == [(1, "11:00")]


def test_only_a_held_event_lists_the_distance_among_its_assumptions() -> None:
    params = {
        "gap": {"value": 30, "confidence": "published", "evidence": ["EV-0174"]},
        "step": {"value": 20, "confidence": "inferred", "evidence": ["EV-0243"]},
    }
    distance = {"rules": ["R-OTHER"], "minutes": "$gap", "step_minutes": "$step"}
    spaced = {**REMINDER, "spacing": distance}
    late = {**OTHER, "when": {**OTHER["when"], "inactive_days_min": 2}}  # only on day 2
    events = simulate(one_lesson(), ruleset(late, spaced, **params))
    first, second = (e for e in events if e.rule == "R-REMINDER")
    assert (f"{first.at:%H:%M}", f"{second.at:%H:%M}") == ("10:00", "10:20")
    assert ("gap", "published") not in first.assumes
    assert ("gap", "published") in second.assumes
    assert ("step", "inferred") in second.assumes


def test_a_lesson_during_the_hold_ends_it() -> None:
    # No condition of its own keeps this reminder back after a lesson. On day 1 it is due at
    # 10:00 and held to 10:20, and the lesson of 10:10 comes first. On day 2 it is due at 10:10.
    plain = {**SPACED, "when": {"push_permission": True}}
    user = scenario([{"day": 0, "at": "10:00"}, {"day": 1, "at": "10:10"}], days=3)
    events = simulate(user, ruleset(OTHER, plain))
    assert times(events, "R-OTHER") == [(1, "09:50"), (2, "09:50")]
    assert times(events, "R-REMINDER") == [(2, "10:30")]


def test_a_spacing_that_names_an_unknown_rule_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown rule R-OTHER"):
        ruleset(SPACED)


def test_a_rule_cannot_keep_its_distance_from_one_that_follows_it() -> None:
    circle = {**REMINDER, "spacing": {"rules": ["R-COPY"], "minutes": 30, "step_minutes": 20}}
    with pytest.raises(ValueError, match="circle"):
        ruleset(circle, COPY)


# --- a silent push -----------------------------------------------------------------------------

SILENT_COPY: dict[str, Any] = {**COPY, "silent": True}


def copies(user: Any, *rule_docs: dict[str, Any]) -> list[Event]:
    events = simulate(user, ruleset(*rule_docs, ladder=LADDER))
    return [e for e in events if e.rule == "R-COPY"]


def test_a_silent_push_to_a_phone_that_is_off_is_sent_once_and_posts_nothing() -> None:
    # The reminder arrives at 10:00 on day 1. Its copy is due at 11:00, when the phone is off.
    user = one_lesson(days=2, phone_off=[span((1, "10:30"), (1, "20:00"))])
    (copy,) = copies(user, REMINDER, SILENT_COPY)
    assert copy.delivery is not None
    assert copy.delivery.sent == (at(1, "11:00"),)
    assert copy.delivery.arrived == at(1, "20:00")
    assert copy.delivery.posts == 0


def test_a_push_that_is_not_silent_is_repeated_and_posted() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "10:30"), (1, "20:00"))])
    (copy,) = copies(user, REMINDER, COPY)
    assert copy.delivery is not None
    assert (copy.delivery.sends, copy.delivery.posts) == (6, 1)


def test_a_silent_push_that_waited_for_the_network_alone_still_posts() -> None:
    # The phone stayed on, so the notification it names can still be showing.
    user = one_lesson(days=2, no_network=[span((1, "10:30"), (1, "20:00"))])
    (copy,) = copies(user, REMINDER, SILENT_COPY)
    assert copy.delivery is not None
    assert (copy.delivery.sends, copy.delivery.posts) == (1, 1)


def test_a_silent_push_to_a_phone_that_is_on_is_an_event_like_any_other() -> None:
    (copy,) = copies(one_lesson(days=2), REMINDER, SILENT_COPY)
    assert (copy.delivery, f"{copy.at:%H:%M}") == (None, "11:00")


def test_a_silent_push_does_not_split_the_sends_of_another_push() -> None:
    # The reminder's sends of 10:00 and 10:05 and those from 10:16 on arrive as one run.
    quiet = {**OTHER, "id": "R-QUIET", "at": {"daily_at": "10:10"}, "silent": True}
    user = one_lesson(days=3, phone_off=[span((1, "08:00"), (2, "09:00"))])
    events = simulate(user, ruleset(REMINDER, quiet, ladder=LADDER))
    posted = {e.rule: e.delivery.posts for e in events if e.delivery is not None}
    assert posted == {"R-REMINDER": 1, "R-QUIET": 0}


def test_only_a_push_can_be_silent() -> None:
    local = {**SILENT_COPY, "surface": "local", "decided_by": "client"}
    with pytest.raises(ValueError, match="silent"):
        ruleset(REMINDER, local)


def test_the_transcript_says_that_a_silent_push_posted_nothing() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "10:30"), (1, "20:00"))])
    rules: RuleSet = ruleset(REMINDER, SILENT_COPY, ladder=LADDER)
    text = render(user, rules, simulate(user, rules))
    assert "sent once while the phone is off, arrives at 20:00 and posts nothing" in text


# --- one follow-up per tag ---------------------------------------------------------------------

LAST_COPY: dict[str, Any] = {
    "id": "R-COPY",
    "emits": "N-PRACTICE-REMINDER",
    "surface": "local",
    "decided_by": "client",
    "at": {"follows": {"rules": ["R-REMINDER", "R-OTHER"], "minutes": 60, "latest": True}},
    "when": {},
    "confidence": "inferred",
    "evidence": ["EV-0079"],
}
EACH_COPY: dict[str, Any] = {
    **LAST_COPY,
    "at": {"follows": {"rules": ["R-REMINDER", "R-OTHER"], "minutes": 60}},
}


def test_a_plain_follower_copies_every_push() -> None:
    events = simulate(one_lesson(days=2), ruleset(OTHER, REMINDER, EACH_COPY))
    assert times(events, "R-COPY") == [(1, "10:50"), (1, "11:00")]


def test_with_latest_only_the_last_push_inside_the_hour_is_followed() -> None:
    events = simulate(one_lesson(days=2), ruleset(OTHER, REMINDER, LAST_COPY))
    assert times(events, "R-COPY") == [(1, "11:00")]


def test_pushes_more_than_the_hour_apart_are_each_followed() -> None:
    early = {**OTHER, "at": {"daily_at": "08:00"}}
    events = simulate(one_lesson(days=2), ruleset(early, REMINDER, LAST_COPY))
    assert times(events, "R-COPY") == [(1, "09:00"), (1, "11:00")]


def test_a_push_that_arrives_as_the_follow_up_is_due_does_not_replace_it() -> None:
    early = {**OTHER, "at": {"daily_at": "09:00"}}
    events = simulate(one_lesson(days=2), ruleset(early, REMINDER, LAST_COPY))
    assert times(events, "R-COPY") == [(1, "10:00"), (1, "11:00")]


def test_pushes_that_arrive_together_get_one_follow_up() -> None:
    user = one_lesson(days=2, phone_off=[span((1, "08:00"), (1, "20:00"))])
    events = simulate(user, ruleset(OTHER, REMINDER, LAST_COPY, ladder=LADDER))
    assert times(events, "R-COPY") == [(1, "21:00")]


def test_latest_needs_minutes() -> None:
    follows = {"rules": ["R-REMINDER"], "clock": "23:50", "latest": True}
    by_clock = {**LAST_COPY, "at": {"follows": follows}}
    with pytest.raises(ValueError, match="latest"):
        ruleset(REMINDER, by_clock)
