from __future__ import annotations

from typing import Any

import pytest

from nrea.sim.engine import simulate
from nrea.sim.model import RuleSet, Scenario
from nrea.sim.transcript import render

DOC: dict[str, Any] = {
    "version": 1,
    "params": {
        "streak_saver_time": {
            "value": "22:00",
            "confidence": "inferred",
            "evidence": ["EV-0013"],
            "note": "Late at night; the hour is not published.",
        },
        "unused": {"value": 1, "confidence": "inferred", "evidence": ["EV-0001"]},
    },
    "rules": [
        {
            "id": "R-SAVER",
            "emits": "N-STREAK-SAVER",
            "surface": "push",
            "decided_by": "unknown",
            "at": {"daily_at": "$streak_saver_time"},
            "when": {"push_permission": True, "lesson_today": False, "streak_min": 1},
            "confidence": "published",
            "evidence": ["EV-0013", "EV-0022"],
        }
    ],
}
RULES = RuleSet.from_dict(DOC)
NAMES = {"N-STREAK-SAVER": "Streak saver"}


def transcript(days: int = 12, lessons: list[dict[str, Any]] | None = None) -> str:
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then silence",
            "platform": "android",
            "start": "2026-01-05",
            "days": days,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": lessons or [{"days": [0, 1], "at": "09:10"}],
        }
    )
    return render(scenario, RULES, simulate(scenario, RULES), names=NAMES)


def test_a_day_after_a_frozen_day_shows_the_streak_the_freeze_kept() -> None:
    scenario = Scenario.from_dict(
        {
            "id": "frozen",
            "title": "One lesson, one freeze",
            "platform": "android",
            "start": "2026-01-05",
            "days": 4,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": [{"days": [0, 1], "at": "09:10"}],
        }
    )
    ruleset = RuleSet.from_dict({**DOC, "freezes": {"start": 1}})
    text = render(scenario, ruleset, simulate(scenario, ruleset), names=NAMES)
    # Day 2 is missed and frozen, so the saver comes on day 3 too, with the streak still at 2.
    assert "### Day 2 (Wed 2026-01-07): at_risk_wau, inactive 1 day, streak 2\n" in text
    day_3 = "### Day 3 (Thu 2026-01-08): at_risk_wau, inactive 2 days, streak 2, kept by a freeze\n"
    assert day_3 in text


def test_the_header_names_the_scenario_and_says_it_is_simulated() -> None:
    text = transcript()
    assert text.startswith("# Transcript: demo\n")
    assert "Two lessons, then silence" in text
    assert "android" in text
    assert "simulated event, not an observation" in text


def test_the_header_states_the_users_settings() -> None:
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then silence",
            "platform": "android",
            "start": "2026-01-05",
            "days": 2,
            "install_at": "09:00",
            "profile": {"push_permission": True, "smart_scheduling": False},
            "lessons": [],
        }
    )
    text = render(scenario, RULES, simulate(scenario, RULES))
    assert "Settings: push permission on, smart scheduling off." in text


def test_a_setting_the_scenario_states_is_listed_with_the_rule_sets_own_value() -> None:
    # A stated setting is no assumption of its events (tests/test_sim_engine.py), so without
    # this table nothing in the transcript says that a value is the scenario's and not the
    # rule set's: the three scenarios of our own install state a stop day of 8 (Q-082, Q-081).
    doc = {**DOC, "params": {**DOC["params"]}}
    doc["params"]["streak_saver_time"] = {**DOC["params"]["streak_saver_time"], "setting": True}
    ruleset = RuleSet.from_dict(doc)
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then silence",
            "platform": "android",
            "start": "2026-01-05",
            "days": 4,
            "install_at": "09:00",
            "profile": {"push_permission": True, "streak_saver_time": "20:03"},
            "lessons": [{"days": [0, 1], "at": "09:10"}],
        }
    )
    text = render(scenario, ruleset, simulate(scenario, ruleset), names=NAMES)
    assert "## Stated by the scenario" in text
    assert "| streak_saver_time | 20:03 | 22:00 | inferred | EV-0013 |" in text
    assert "| 20:03 | N-STREAK-SAVER Streak saver | push | unknown | published " in text
    # A setting that is not stated stays an assumption, and such a transcript has no table.
    assert "## Stated by the scenario" not in transcript()
    assert "| push_permission |" not in text


def test_a_sent_event_row_shows_label_evidence_assumptions_and_rule() -> None:
    row = (
        "| 22:00 | N-STREAK-SAVER Streak saver | push | unknown | published "
        "| EV-0013, EV-0022 | streak_saver_time (inferred) | R-SAVER |"
    )
    assert row in transcript()


LATE_LESSON = [{"days": [0, 1], "at": "09:10"}, {"day": 2, "at": "23:00"}]


def test_on_a_day_with_a_send_the_users_actions_are_context_rows() -> None:
    # Day 2: the streak saver at 22:00, then a lesson at 23:00.
    assert "| 23:00 | user: lesson | | | | | | |" in transcript(lessons=LATE_LESSON)


def test_an_active_day_header_shows_the_lifecycle_state_and_streak() -> None:
    assert "### Day 2 (Wed 2026-01-07): current, streak 3" in transcript(lessons=LATE_LESSON)


def test_days_on_which_nothing_is_sent_collapse_even_when_the_user_practices() -> None:
    text = transcript()
    assert "### Days 0 to 1: nothing is sent" in text
    assert "State: new from day 0, current from day 1." in text
    assert "User: install at 09:00 on day 0; lesson at 09:10 on days 0-1." in text
    assert "### Day 0 (" not in text


def test_with_the_permission_off_a_quiet_block_says_shown_and_not_sent() -> None:
    # An install that had denied the permission was sent a practice push and a streak saver all
    # the same, and Android showed neither (Q-090). So for a profile with the permission off the
    # transcript claims only what shows; "sent" stays the word where the permission is on.
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then silence",
            "platform": "android",
            "start": "2026-01-05",
            "days": 12,
            "install_at": "09:00",
            "profile": {"push_permission": False},
            "lessons": [{"days": [0, 1], "at": "09:10"}],
        }
    )
    text = render(scenario, RULES, simulate(scenario, RULES), names=NAMES)
    assert "### Days 0 to 11: nothing is shown" in text
    assert "Nothing is shown or asked in this scenario." in text
    assert "nothing is sent" not in text.lower()
    assert "nothing is shown" not in transcript()


def test_a_quiet_block_without_user_actions_has_no_user_line() -> None:
    quiet = transcript().split("### Days 3 to 11: nothing is sent")[1]
    assert "User:" not in quiet.split("##")[0]


def test_an_inactive_day_header_shows_how_long_the_user_has_been_away() -> None:
    assert "### Day 2 (Wed 2026-01-07): at_risk_wau, inactive 1 day, streak 2" in transcript()


def test_quiet_days_collapse_into_one_block_that_names_the_state_changes() -> None:
    text = transcript()
    assert "### Days 3 to 11: nothing is sent" in text
    assert "State: at_risk_wau from day 3, at_risk_mau from day 8." in text
    assert "### Day 4" not in text


HAPTIC: dict[str, Any] = {
    "id": "R-HAPTIC",
    "channel": "haptic",
    "applies_to": ["R-SAVER"],
    "when": {"profile": {"response_rate_2h": {"max": 0.3}}},
    "decided_by": "client",
    "confidence": "confirmed",
    "evidence": ["EV-0106"],
}


def channel_transcript(rate: float) -> str:
    rules = RuleSet.from_dict({**DOC, "channels": [HAPTIC]})
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "One lesson, then a streak at risk",
            "platform": "android",
            "start": "2026-01-05",
            "days": 2,
            "install_at": "09:00",
            "profile": {"push_permission": True, "response_rate_2h": rate},
            "lessons": [{"day": 0, "at": "09:10"}],
        }
    )
    return render(scenario, rules, simulate(scenario, rules), names=NAMES)


def test_an_event_on_a_channel_names_the_channel_and_the_channel_rule() -> None:
    row = (
        "| 22:00 | N-STREAK-SAVER Streak saver, haptic channel | push | unknown | published "
        "| EV-0013, EV-0022 | streak_saver_time (inferred) | R-SAVER + R-HAPTIC |"
    )
    assert row in channel_transcript(0.2)


def test_the_channels_table_gives_each_channel_rule_its_label_and_evidence() -> None:
    text = channel_transcript(0.2)
    assert "## Channels" in text
    assert "| R-HAPTIC | haptic | R-SAVER | client | confirmed | EV-0106 |" in text


def test_a_transcript_without_channel_events_has_no_channels_table() -> None:
    assert "## Channels" not in channel_transcript(0.5)
    assert "haptic" not in channel_transcript(0.5)


def test_the_assumptions_table_lists_only_the_parameters_that_were_used() -> None:
    text = transcript()
    assert (
        "| streak_saver_time | 22:00 | inferred | EV-0013 "
        "| Late at night; the hour is not published. |"
    ) in text
    assert "| unused |" not in text


def test_the_totals_table_counts_each_id_and_lists_its_days() -> None:
    assert "| N-STREAK-SAVER Streak saver | 1 | 2 |" in transcript()


def test_the_output_ends_with_exactly_one_newline() -> None:
    text = transcript()
    assert text.endswith("\n") and not text.endswith("\n\n")


def test_the_scenario_description_is_printed_under_the_title() -> None:
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then silence",
            "description": "It tests the streak saver.",
            "platform": "android",
            "start": "2026-01-05",
            "days": 2,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": [],
        }
    )
    text = render(scenario, RULES, simulate(scenario, RULES))
    assert "Two lessons, then silence\n\nIt tests the streak saver.\n" in text


# --- a phone that is off, and a contact (Q-054, from the real sends of Q-055) --------------------

WAITING = RuleSet.from_dict({**DOC, "delivery": {"resend_minutes": [5, 16, 17, 32, 80]}})
SAVER_ROW_END = (
    "| push | unknown | published | EV-0013, EV-0022 | streak_saver_time (inferred) | R-SAVER |"
)


def phone_transcript(rules: RuleSet = WAITING, **more: Any) -> str:
    """Two lessons, a streak saver due at 22:00 on day 2, and whatever the phone does."""
    scenario = Scenario.from_dict(
        {
            "id": "demo",
            "title": "Two lessons, then a phone that is off",
            "platform": "android",
            "start": "2026-01-05",
            "days": 5,
            "install_at": "09:00",
            "profile": {"push_permission": True},
            "lessons": [{"days": [0, 1], "at": "09:10"}],
            **more,
        }
    )
    return render(scenario, rules, simulate(scenario, rules), names=NAMES)


OVERNIGHT = [{"from": {"day": 2, "at": "21:00"}, "to": {"day": 3, "at": "08:00"}}]
# The streak saver as the phone posts it: with a timeout that ends at the next midnight.
UNTIL_MIDNIGHT = RuleSet.from_dict(
    {
        **DOC,
        "delivery": {"resend_minutes": [5, 16, 17, 32, 80]},
        "rules": [{**DOC["rules"][0], "timeout": "midnight"}],
    }
)
WRONG_MIDNIGHT = ", counting down to the midnight after it arrives, a day late |"


def test_a_push_with_a_timeout_at_midnight_that_arrives_a_day_late_counts_to_the_wrong_one() -> (
    None
):
    text = phone_transcript(UNTIL_MIDNIGHT, phone_off=OVERNIGHT)
    assert "arrives on day 3 at 08:00 and is posted once" + WRONG_MIDNIGHT in text


def test_one_that_arrives_before_its_own_midnight_counts_to_the_right_one() -> None:
    evening = [{"from": {"day": 2, "at": "21:00"}, "to": {"day": 2, "at": "22:10"}}]
    assert "counting down" not in phone_transcript(UNTIL_MIDNIGHT, phone_off=evening)


def test_a_push_without_a_timeout_says_nothing_about_midnight() -> None:
    assert "counting down" not in phone_transcript(phone_off=OVERNIGHT)


def test_an_unknown_timeout_is_refused_when_rules_load() -> None:
    doc = {**DOC, "rules": [{**DOC["rules"][0], "timeout": "noon"}]}
    with pytest.raises(ValueError, match="timeout"):
        RuleSet.from_dict(doc)


def test_a_push_that_waited_says_how_often_it_was_sent_and_when_it_arrived() -> None:
    row = (
        "| 22:00 | N-STREAK-SAVER Streak saver, sent 6 times while the phone is off, "
        "arrives on day 3 at 08:00 and is posted once " + SAVER_ROW_END
    )
    assert row in phone_transcript(phone_off=OVERNIGHT)


def test_a_push_that_arrives_the_same_day_names_only_the_time() -> None:
    evening = [{"from": {"day": 2, "at": "21:00"}, "to": {"day": 2, "at": "22:10"}}]
    text = phone_transcript(phone_off=evening)
    assert "sent twice while the phone is off, arrives at 22:10 and is posted once |" in text


def test_a_push_that_never_arrives_says_so() -> None:
    text = phone_transcript(phone_off=[{"from": {"day": 2, "at": "21:00"}}])
    assert "sent 6 times while the phone is off, not delivered by the end of the scenario |" in text


def test_the_phone_going_off_and_coming_back_are_context_rows() -> None:
    text = phone_transcript(phone_off=OVERNIGHT)
    assert "| 21:00 | phone: off | | | | | | |" in text
    assert (
        "| 08:00 | phone: on. 6 messages arrive at once and the phone posts 1 | | | | | | |" in text
    )


def test_a_day_on_which_only_a_late_push_arrives_gets_its_own_table() -> None:
    assert "### Day 3 (Thu 2026-01-08): at_risk_wau, inactive 2 days, streak 0" in phone_transcript(
        phone_off=OVERNIGHT
    )


def test_a_phone_that_comes_back_to_nothing_just_comes_back() -> None:
    morning = [{"from": {"day": 2, "at": "06:00"}, "to": {"day": 2, "at": "08:00"}}]
    assert "| 08:00 | phone: on | | | | | | |" in phone_transcript(phone_off=morning)


def test_a_contact_is_a_context_row_of_the_app() -> None:
    text = phone_transcript(contacts=[{"day": 2, "at": "20:01"}])
    assert "| 20:01 | app: contact with the server, no lesson | | | | | | |" in text


def test_a_quiet_block_lists_what_the_phone_did_on_a_line_of_its_own() -> None:
    quiet = [{"from": {"day": 3, "at": "06:00"}, "to": {"day": 4, "at": "08:00"}}]
    text = phone_transcript(phone_off=quiet, contacts=[{"day": 4, "at": "09:00"}])
    assert "Phone: off at 06:00 on day 3; on at 08:00 on day 4; contact at 09:00 on day 4." in text
    assert "User: phone" not in text


def test_a_phone_without_a_network_is_a_context_row_with_what_the_network_brings() -> None:
    text = phone_transcript(no_network=OVERNIGHT)
    assert "| 21:00 | phone: no network | | | | | | |" in text
    back = "| 08:00 | phone: network back. 6 messages arrive at once and the phone posts 1 |"
    assert back in text


def test_a_push_that_waited_for_the_network_says_so() -> None:
    text = phone_transcript(no_network=OVERNIGHT)
    assert "sent 6 times while the phone has no network, arrives" in text
    assert "while the phone is off" not in text
