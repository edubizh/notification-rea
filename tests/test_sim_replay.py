"""The simulator beside the real sends to our own install (Q-054, Q-055, Q-058, Q-070, Q-082).

``findings/sim/observed/q055-install.yaml`` lists what the server sent to one install over eleven
days, read from Firebase's send times (EV-0126, EV-0129, EV-0131, EV-0132, EV-0134, EV-0243,
EV-0259), and what the phone posted (EV-0135, EV-0244, EV-0260).
``findings/sim/scenarios/q055-install.yaml`` is the same install as a scenario. The tests hold
four things:

* fed the observed send times, the delivery rules give the messages and the posts the phone saw;
* fed the observed sends of the churn-prevention pushes, the distance rule gives the minute of
  each evening's reminder;
* every observed send has its simulated event, as close as the file says, or the file says what
  the simulator has instead;
* the simulator sends nothing else in the hours that were read, except what the file lists.

A disagreement is written into the file, so a rule change that removes one fails here until the
file is brought along.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.delivery import held, posts, send_times
from nrea.sim.model import Event

from .conftest import REPO

PATHS = RepoPaths(REPO)
OBSERVED: dict[str, Any] = yamlio.load(PATHS.sim_rules.parent / "observed" / "q055-install.yaml")
SCENARIO, RULES, EVENTS = files.simulate_scenario(PATHS, OBSERVED["scenario"])
LADDER: list[int] = RULES.params["resend_minutes"].value
READ_UNTIL = datetime.combine(
    SCENARIO.start + timedelta(days=OBSERVED["read_until"]["day"]),
    datetime.strptime(OBSERVED["read_until"]["at"], "%H:%M").time(),
)
# The kinds the server sent again and again to a phone that was off: the practice pushes, the
# streak savers and the stop notice (EV-0259). A silent push and the one campaign push were each
# sent once (EV-0243, EV-0259).
REPEATED = ("practice", "streak_saver", "passive_aggressive")
RE_POST = "remove_and_resend_silent"
# The kinds that are no notification of their own: the phone posted nothing for one that waited.
SILENT = (RE_POST, "silent_tracking_push")


def moment(entry: dict[str, Any]) -> datetime:
    """An entry's day and its time, which has seconds where Firebase gave them."""
    clock = entry["at"] if len(entry["at"]) == 8 else entry["at"] + ":00"
    day = SCENARIO.start + timedelta(days=entry["day"])
    return datetime.combine(day, datetime.strptime(clock, "%H:%M:%S").time())


def pair() -> tuple[list[tuple[dict[str, Any], Event]], list[Event]]:
    """Each observed entry with the simulated event that stands for it, and what is left over.

    An entry takes the nearest event of its rule on its day that no earlier entry took.
    """
    left = [e for e in EVENTS if e.kind == "notification" and e.at <= READ_UNTIL]
    pairs = []
    for entry in [*OBSERVED["sends"], *OBSERVED["phone"]]:
        if entry["rule"] is None:
            continue
        candidates = [e for e in left if e.rule == entry["rule"] and e.day == entry["day"]]
        assert candidates, f"no simulated {entry['rule']} on day {entry['day']} for {entry['at']}"
        nearest = min(candidates, key=lambda e: abs(e.at - moment(entry)))
        left.remove(nearest)
        pairs.append((entry, nearest))
    return pairs, left


# --- the delivery rules, fed the observed sends ------------------------------------------------


# What was sent while the phone was off, and so waited at Firebase for the next reconnect.
WAITED = sorted(
    (send for send in OBSERVED["sends"] if SCENARIO.is_off(moment(send))), key=lambda s: moment(s)
)


def reconnect_after(first: datetime) -> datetime:
    return min(moment(r) for r in OBSERVED["reconnects"] if moment(r) > first)


def queue(send: dict[str, Any]) -> tuple[datetime, ...]:
    """The sends of a push from its observed first send to its receipt: on the server's ladder
    for the kinds it repeats, one send for the others."""
    first = moment(send)
    ladder = LADDER if send["type"] in REPEATED else ()
    return send_times(first, ladder, reconnect_after(first), SCENARIO.end)


def waiting_at(reconnect: dict[str, Any], silent: bool) -> list[tuple[datetime, ...]]:
    """The sends of everything that waited for this reconnect: the notifications or the silent
    pushes."""
    back = moment(reconnect)
    return [
        queue(send)
        for send in WAITED
        if reconnect_after(moment(send)) == back and (send["type"] in SILENT) == silent
    ]


def test_the_ladder_gives_each_observed_push_the_number_of_sends_it_had() -> None:
    assert len(WAITED) == 32
    assert sum(send["type"] in REPEATED for send in WAITED) == 21
    for send in WAITED:
        assert len(queue(send)) == send["sent"], f"{send['at']} on day {send['day']}"


def test_the_stop_notice_was_repeated_like_a_practice_push() -> None:
    # Six sends on the ladder to the phone that was off, under the type passive_aggressive
    # (EV-0259). The ladder was read from practice pushes and streak savers, so this tests it.
    (notice,) = [send for send in OBSERVED["sends"] if send["type"] == "passive_aggressive"]
    assert (notice["day"], notice["at"], notice["sent"]) == (8, "19:01:35", 6)
    assert len(queue(notice)) == 6


def test_a_push_that_reached_a_phone_that_was_on_was_sent_once() -> None:
    online = [send for send in OBSERVED["sends"] if not SCENARIO.is_off(moment(send))]
    assert [send["sent"] for send in online] == [1] * 4


def test_fed_the_observed_sends_the_phone_gets_the_messages_it_got() -> None:
    for reconnect in OBSERVED["reconnects"]:
        waiting = waiting_at(reconnect, silent=False) + waiting_at(reconnect, silent=True)
        assert sum(len(queue) for queue in waiting) == reconnect["messages"]


def test_fed_the_observed_sends_the_phone_posts_what_it_posted() -> None:
    # A silent re-post that waited posts nothing: the phone had been off, and no notification
    # was left to post again (EV-0244). So the posts are those of the notifications.
    for reconnect in OBSERVED["reconnects"]:
        assert sum(posts(waiting_at(reconnect, silent=False))) == reconnect["posts"]


def test_the_fourth_reconnect_brings_the_stop_notice_and_one_silent_push() -> None:
    # Seven messages for two pushes: the notice sent six times and posted once, and a silent push
    # of a kind the build does not hold, sent once (EV-0259, EV-0260). No silent re-post waited.
    fourth = OBSERVED["reconnects"][3]
    assert (fourth["day"], fourth["messages"], fourth["posts"]) == (10, 7, 1)
    assert posts(waiting_at(fourth, silent=False)) == [1]
    assert [len(sent) for sent in waiting_at(fourth, silent=True)] == [1]
    assert not [send for send in OBSERVED["sends"] if send["day"] > 4 and send["type"] == RE_POST]


def test_the_third_reconnect_is_a_test_of_the_posting_rule_and_not_a_fit() -> None:
    # The rule was read from the 27 posts of 2026-12-06 (EV-0135). Three days later it gives each
    # of the ten notifications its number of posts, as the phone's own log has them (EV-0244).
    third = OBSERVED["reconnects"][2]
    assert (third["day"], third["messages"], third["posts"]) == (7, 64, 16)
    assert posts(waiting_at(third, silent=False)) == [1, 2, 2, 1, 2, 1, 2, 2, 2, 1]
    assert len(waiting_at(third, silent=True)) == 9


def test_the_observed_file_counts_what_the_findings_count() -> None:
    # 140 messages over eleven days: 69 by 2026-12-06, 64 at the reconnect of 2026-12-09 and 7 at
    # the reconnect of 2026-12-12 (findings/longitudinal/README.md).
    sends = OBSERVED["sends"]
    assert sum(send["sent"] for send in sends) == 140
    assert sum(send["type"] == "practice" for send in sends) == 18
    assert sum(send.get("churn_prevention", False) for send in sends) == 11
    assert sum(send["type"] == "streak_saver" for send in sends) == 3
    assert sum(send["type"] == RE_POST for send in sends) == 12
    assert sum(send["type"] == "year_in_review" for send in sends) == 1
    assert sum(send["type"] == "passive_aggressive" for send in sends) == 1
    assert sum(send["type"] == "silent_tracking_push" for send in sends) == 1


def test_the_file_sorts_its_sends_into_matched_disagreeing_and_unruled() -> None:
    # The counts that findings/sim/README.md gives: 27 of 36 within the stated distance, seven
    # named disagreements, two sends without a rule.
    sends = OBSERVED["sends"]
    unruled = [send for send in sends if send["rule"] is None]
    disagreeing = [send for send in sends if "simulated" in send]
    matched = [send for send in sends if send["rule"] is not None and "simulated" not in send]
    assert (len(sends), len(matched), len(disagreeing), len(unruled)) == (36, 27, 7, 2)
    by_rule = {rule: sum(send["rule"] == rule for send in matched) for rule in RULES_MATCHED}
    assert by_rule == RULES_MATCHED
    by_rule = {rule: sum(send["rule"] == rule for send in disagreeing) for rule in RULES_APART}
    assert by_rule == RULES_APART


# How many observed sends each rule matches within the stated distance.
RULES_MATCHED = {
    "R-PRACTICE-REMINDER": 5,
    "R-CHURN-PREVENTION-PUSH": 7,
    "R-CHURN-PREVENTION-SECOND": 4,
    "R-SERVER-REPOST-PRACTICE": 9,
    "R-SERVER-REPOST-STREAK-SAVER": 2,
}
# The named disagreements, by rule: the streak saver's hour on three evenings and its re-post,
# two evenings on which the stand-in minute of the second churn-prevention push holds the
# reminder otherwise than the install's push did, and the stop notice's hour.
RULES_APART = {
    "R-STREAK-SAVER": 3,
    "R-SERVER-REPOST-STREAK-SAVER": 1,
    "R-PRACTICE-REMINDER": 2,
    "R-REMINDER-STOP-NOTICE": 1,
}


def test_the_seventh_day_is_matched_once_the_scenario_states_the_stop_it_measured() -> None:
    # The published seven days stay the rule set's value. The scenario states the eighth day, on
    # which the install's notice came, and with it the three pushes of the seventh day have
    # their rules: none of that day's sends is a disagreement or without a rule.
    assert RULES.params["stop_after_days"].value == 7
    assert RULES.params["stop_after_days"].setting
    assert SCENARIO.profile["stop_after_days"] == 8
    seventh = [send for send in OBSERVED["sends"] if send["day"] == 7]
    assert [send["rule"] for send in seventh] == [
        "R-CHURN-PREVENTION-PUSH",
        "R-CHURN-PREVENTION-SECOND",
        "R-PRACTICE-REMINDER",
    ]
    assert not [send for send in seventh if "simulated" in send]


def test_the_stop_notice_is_on_the_measured_day_and_an_hour_from_the_simulated_minute() -> None:
    # The day is the scenario's own statement, so it agrees by construction. The hour is not:
    # the simulator sends the notice at the reminder's minute, the install got it an hour before.
    (notice,) = [e for e in EVENTS if e.rule == "R-REMINDER-STOP-NOTICE"]
    (seen,) = [send for send in OBSERVED["sends"] if send["rule"] == "R-REMINDER-STOP-NOTICE"]
    assert (notice.day, f"{notice.at:%H:%M}") == (seen["day"], seen["simulated"]) == (8, "20:01")
    assert notice.at - moment(seen) == timedelta(minutes=59, seconds=25)
    # Nothing of a practice kind is simulated after it, as nothing was received after it.
    practice = ("R-PRACTICE-REMINDER", "R-CHURN-PREVENTION-PUSH", "R-CHURN-PREVENTION-SECOND")
    assert not [e for e in EVENTS if e.rule in practice and e.day >= 8]
    assert not [s for s in OBSERVED["sends"] if s["type"] == "practice" and s["day"] > 7]


def test_the_payloads_left_the_one_hour_copy_to_the_phone_from_the_seventh_day_on() -> None:
    by_client = [send for send in OBSERVED["sends"] if send.get("resend_driver") == "client"]
    assert [(send["day"], send["type"]) for send in by_client] == [
        *[(7, "practice")] * 3,
        (8, "passive_aggressive"),
    ]
    assert all("resend_driver" not in send for send in OBSERVED["sends"] if send["day"] < 7)


# --- the distance rule, fed the observed sends --------------------------------------------------


def test_fed_the_observed_sends_the_distance_rule_gives_each_evening_reminder() -> None:
    base = OBSERVED["reminder_base"]
    minutes = RULES.params["reminder_spacing_minutes"].value
    step = RULES.params["reminder_spacing_step_minutes"].value
    others = [sent for send in WAITED if send.get("churn_prevention") for sent in queue(send)]
    evenings = [
        send
        for send in OBSERVED["sends"]
        if send["type"] == "practice"
        and not send.get("churn_prevention")
        and send["day"] >= base["from_day"]
    ]
    assert [send["day"] for send in evenings] == [2, 3, 4, 5, 6, 7]
    waits = []
    for send in evenings:
        due = moment({"day": send["day"], "at": base["at"]})
        out = held(due, others, minutes, step)
        waits.append(round((out - due) / timedelta(minutes=1)))
        assert abs(out - moment(send)) <= timedelta(seconds=base["within_seconds"]), send["at"]
    assert waits == [0, 0, 0, 40, 20, 40]


# --- the scenario beside the observed sends -----------------------------------------------------


def test_every_observed_send_has_its_simulated_event_or_a_named_disagreement() -> None:
    pairs, _ = pair()
    for entry, event in pairs:
        where = f"{entry['rule']} on day {entry['day']}, observed at {entry['at']}"
        if "simulated" in entry:
            # A disagreement the file names: the simulator's time, to the minute.
            assert f"{event.at:%H:%M}" == entry["simulated"], where
            assert entry["gap"], where
            assert abs(event.at - moment(entry)) > timedelta(minutes=1), f"{where}: no gap left"
        else:
            allowed = timedelta(minutes=entry.get("within_minutes", 1))
            assert abs(event.at - moment(entry)) <= allowed, where


def test_each_push_is_sent_as_often_as_the_server_sent_it() -> None:
    pairs, _ = pair()
    for entry, event in pairs:
        if "sent" in entry:
            sends = event.delivery.sends if event.delivery else 1
            expected = entry.get("simulated_sent", entry["sent"])
            assert sends == expected, f"{entry['rule']} on day {entry['day']} at {entry['at']}"
        # Only a disagreement may say that the simulator sends it another number of times.
        assert "simulated_sent" not in entry or "simulated" in entry


def test_an_observed_entry_without_a_rule_says_why() -> None:
    unruled = [send for send in OBSERVED["sends"] if send["rule"] is None]
    assert [(send["day"], send["at"]) for send in unruled] == [
        (6, "19:47:41"),  # the campaign push
        (10, "12:01:05"),  # the silent push of a kind the build does not hold
    ]
    # The phone's own one-hour follow-up, for the practice pushes of the seventh day and for the
    # stop notice: the scenario keeps the server's re-post on, so its phone sets none.
    by_itself = [entry for entry in OBSERVED["phone"] if entry["rule"] is None]
    assert [(entry["day"], entry["at"]) for entry in by_itself] == [
        (7, "22:55:14"),
        (10, "21:11:30"),
    ]
    assert all(entry["gap"] for entry in [*unruled, *by_itself])


def test_the_simulator_sends_nothing_else_in_the_hours_that_were_read() -> None:
    # An entry of `not_seen` may stand for several events of one rule at one minute (`count`).
    _, left = pair()
    extra = sorted((e.day, f"{e.at:%H:%M}", e.rule) for e in left)
    listed = sorted(
        (n["day"], n["at"], n["rule"])
        for n in OBSERVED["not_seen"]
        for _ in range(n.get("count", 1))
    )
    assert extra == listed
    assert all(n["why"] for n in OBSERVED["not_seen"])


def test_the_server_re_posts_of_the_seventh_evening_are_listed_as_not_seen() -> None:
    # The scenario's one switch keeps the server's re-post on, so an hour after the return of
    # 2026-12-09 the simulator sends a silent re-post for each of the nine practice pushes that
    # arrived. The install's queue held none (EV-0259).
    late = [n for n in OBSERVED["not_seen"] if n["rule"] == "R-SERVER-REPOST-PRACTICE"]
    assert [(n["day"], n["at"], n["count"]) for n in late] == [(7, "23:55", 9)]
    sent = [e for e in EVENTS if e.rule == "R-SERVER-REPOST-PRACTICE" and e.day == 7]
    assert len(sent) == 9
    assert all(e.delivery and e.delivery.sends == 1 and e.delivery.posts == 0 for e in sent)


def test_the_reconnects_bring_what_the_file_says_the_simulator_brings() -> None:
    for reconnect in OBSERVED["reconnects"]:
        back = moment(reconnect).replace(second=0)
        waited = [e.delivery for e in EVENTS if e.delivery and e.delivery.arrived == back]
        got = {"messages": sum(d.sends for d in waited), "posts": sum(d.posts for d in waited)}
        seen = {"messages": reconnect["messages"], "posts": reconnect["posts"]}
        assert got == reconnect.get("simulated", seen), f"day {reconnect['day']}"
        if "simulated" in reconnect:
            assert got != seen and reconnect["gap"]


def test_the_scenario_is_the_install_as_it_was_read() -> None:
    assert SCENARIO.platform == "android"
    assert f"{SCENARIO.start:%Y-%m-%d}" == OBSERVED["start"]
    assert [f"{at:%d %H:%M}" for at in SCENARIO.lessons] == ["02 03:07"]
    assert [f"{at:%d %H:%M}" for at in SCENARIO.contacts] == ["03 20:01"]
    # The phone is back at the minutes of the four reconnects, and off again at the last
    # minute that was read.
    backs = [moment(r).replace(second=0) for r in OBSERVED["reconnects"]]
    assert len(backs) == 4
    assert [back for _, back in SCENARIO.off if back < SCENARIO.end] == backs
    assert SCENARIO.off[-1][0] == READ_UNTIL
    # After the fourth read the phone stayed on without a network, on the real clock, until it
    # was powered off: the one span of that kind, from the minute the network went off.
    ((unplugged, powered_off),) = SCENARIO.offline
    assert f"{unplugged:%d %H:%M}" == "12 21:26"
    assert powered_off == READ_UNTIL


def test_every_entry_of_the_observed_file_cites_evidence() -> None:
    entries = [*OBSERVED["sends"], *OBSERVED["phone"], *OBSERVED["reconnects"]]
    assert all(entry["evidence"] for entry in [*entries, OBSERVED["reminder_base"]])
