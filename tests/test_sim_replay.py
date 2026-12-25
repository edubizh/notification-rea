"""The simulator beside the real sends to our own install (Q-054, Q-055, Q-058, Q-070, Q-082,
Q-085).

``findings/sim/observed/q055-install.yaml`` lists what one install received from the server over
fifteen days, read from Firebase's send times (EV-0126, EV-0129, EV-0131, EV-0132, EV-0134,
EV-0243, EV-0259, EV-0302, EV-0309), and what the phone posted (EV-0135, EV-0244, EV-0260,
EV-0303, EV-0309). ``findings/sim/scenarios/q055-install.yaml`` is the same install as a
scenario. The tests hold five things:

* fed the observed send times, the delivery rules give the messages and the posts the phone saw;
* fed the observed sends of the churn-prevention pushes, the distance rule gives the minute of
  each evening's reminder;
* every observed send has its simulated event, as close as the file says, or the file says what
  the simulator has instead;
* the simulator sends nothing else in the hours that were read, except what the file lists;
* after the stop notice the rule set sends no practice push, and the install received two on its
  fourteenth day, a day after one open without a lesson. No rule is built for that return
  (Q-085): the tests name the two pushes, hold the timing that both readings of the return share,
  and say what the rules give with the stop lifted.

A disagreement is written into the file, so a rule change that removes one fails here until the
file is brought along.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.delivery import held, posts, send_times
from nrea.sim.engine import simulate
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
# streak savers and the stop notice (EV-0259). A silent push and each of the two campaign pushes
# were received once (EV-0243, EV-0259, EV-0302).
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


def away(at: datetime) -> bool:
    """The phone is off, or on without a network: what the server sends then waits at Firebase."""
    return SCENARIO.is_off(at) or SCENARIO.is_offline(at)


# What was sent while the phone was away, and so waited at Firebase for the next reconnect.
WAITED = sorted((send for send in OBSERVED["sends"] if away(moment(send))), key=lambda s: moment(s))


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
    assert len(WAITED) == 39
    assert sum(send["type"] in REPEATED for send in WAITED) == 23
    for send in WAITED:
        assert len(queue(send)) == send["sent"], f"{send['at']} on day {send['day']}"


def test_the_stop_notice_was_repeated_like_a_practice_push() -> None:
    # Six sends on the ladder to the phone that was off, under the type passive_aggressive
    # (EV-0259). The ladder was read from practice pushes and streak savers, so this tests it.
    (notice,) = [send for send in OBSERVED["sends"] if send["type"] == "passive_aggressive"]
    assert (notice["day"], notice["at"], notice["sent"]) == (8, "19:01:35", 6)
    assert len(queue(notice)) == 6


def test_a_push_that_reached_a_phone_that_was_on_was_sent_once() -> None:
    online = [send for send in OBSERVED["sends"] if not away(moment(send))]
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


def test_the_fifth_reconnect_brings_a_campaign_push_and_two_silent_pushes() -> None:
    # Three messages, each received once: a second campaign push about the year in review and
    # the silent pushes of 2026-12-13 and 12-14; no practice push (EV-0302). The phone posted the
    # campaign push once (EV-0303).
    fifth = OBSERVED["reconnects"][4]
    assert (fifth["day"], fifth["messages"], fifth["posts"]) == (13, 3, 1)
    assert posts(waiting_at(fifth, silent=False)) == [1]
    assert [len(sent) for sent in waiting_at(fifth, silent=True)] == [1, 1]


def test_the_sixth_reconnect_brings_two_practice_pushes_six_times_each() -> None:
    # Fourteen messages for four pushes: two practice pushes on the ladder, six sends each, and
    # two silent pushes (EV-0309). Their ladders lie twelve hours apart, so the posting rule
    # gives one post each, and the phone posted two. A rule of one post for each notification
    # would give the same two, so this tests little.
    sixth = OBSERVED["reconnects"][5]
    assert (sixth["day"], sixth["messages"], sixth["posts"]) == (14, 14, 2)
    assert [len(sent) for sent in waiting_at(sixth, silent=False)] == [6, 6]
    assert posts(waiting_at(sixth, silent=False)) == [1, 1]
    assert [len(sent) for sent in waiting_at(sixth, silent=True)] == [1, 1]


def test_the_observed_file_counts_what_the_findings_count() -> None:
    # 157 messages over fifteen days: 69 by 2026-12-06, 64 at the reconnect of 2026-12-09, 7 at
    # that of 2026-12-12, 3 at that of 2026-12-15 and 14 at that of 2026-12-16
    # (findings/longitudinal/README.md).
    sends = OBSERVED["sends"]
    assert sum(send["sent"] for send in sends) == 157
    assert [r["messages"] for r in OBSERVED["reconnects"]] == [12, 53, 64, 7, 3, 14]
    assert sum(send["type"] == "practice" for send in sends) == 20
    assert sum(send.get("churn_prevention", False) for send in sends) == 12
    assert sum(send["type"] == "streak_saver" for send in sends) == 3
    assert sum(send["type"] == RE_POST for send in sends) == 12
    assert sum(send["type"] == "year_in_review" for send in sends) == 2
    assert sum(send["type"] == "passive_aggressive" for send in sends) == 1
    # One silent push of the kind the build does not name on each of 2026-12-12 to 12-16.
    silent = [send["day"] for send in sends if send["type"] == "silent_tracking_push"]
    assert silent == [10, 11, 12, 13, 14]


def test_the_file_sorts_its_sends_into_matched_disagreeing_and_unruled() -> None:
    # The counts that findings/sim/README.md gives: 27 of 43 within the stated distance, seven
    # named disagreements, nine sends without a rule. The seven sends of the eleventh to
    # fourteenth day are all among the nine.
    sends = OBSERVED["sends"]
    unruled = [send for send in sends if send["rule"] is None]
    disagreeing = [send for send in sends if "simulated" in send]
    matched = [send for send in sends if send["rule"] is not None and "simulated" not in send]
    assert (len(sends), len(matched), len(disagreeing), len(unruled)) == (43, 27, 7, 9)
    assert [send["rule"] for send in sends if send["day"] > 10] == [None] * 7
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
    # Nothing of a practice kind is simulated after it. The install received none with a send
    # time in the five days and eight hours after the notice's first send, and then two on the
    # fourteenth day, a day after one open (EV-0309; the tests of the return, below).
    assert not [e for e in EVENTS if e.rule in PRACTICE and e.day >= 8]
    later = [s for s in OBSERVED["sends"] if s["type"] == "practice" and s["day"] > 7]
    assert [(s["day"], s["at"]) for s in later] == [(14, "03:11:41"), (14, "16:04:52")]
    assert moment(later[0]) - moment(seen) == timedelta(days=5, hours=8, minutes=10, seconds=6)


# The rules that send a push of the type practice.
PRACTICE = ("R-PRACTICE-REMINDER", "R-CHURN-PREVENTION-PUSH", "R-CHURN-PREVENTION-SECOND")


def test_the_payloads_left_the_one_hour_copy_to_the_phone_from_the_seventh_day_on() -> None:
    # Every push with words from the seventh day on said `client`: the three practice pushes of
    # that day, the stop notice, the second campaign push and the two practice pushes after the
    # open (EV-0243, EV-0259, EV-0302, EV-0309). The silent pushes carry no such key (EV-0302).
    by_client = [send for send in OBSERVED["sends"] if send.get("resend_driver") == "client"]
    assert [(send["day"], send["type"]) for send in by_client] == [
        *[(7, "practice")] * 3,
        (8, "passive_aggressive"),
        (12, "year_in_review"),
        *[(14, "practice")] * 2,
    ]
    assert all("resend_driver" not in send for send in OBSERVED["sends"] if send["day"] < 7)
    with_words = [s for s in OBSERVED["sends"] if s["day"] >= 7 and s["type"] not in SILENT]
    assert with_words == by_client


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
        and base["from_day"] <= send["day"] <= base["to_day"]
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
        (11, "02:05:55"),  # the same kind, one a day
        (12, "06:38:46"),
        (12, "18:02:26"),  # the second campaign push, in the pause
        (13, "06:41:34"),
        (14, "03:11:41"),  # the practice push a day after the open
        (14, "07:35:16"),
        (14, "16:04:52"),  # the flagged practice push of that afternoon
    ]
    # The phone's own one-hour follow-up, for the practice pushes of the seventh day, the stop
    # notice, the second campaign push and the flagged push of the fourteenth day: the scenario
    # keeps the server's re-post on, so its phone sets none.
    by_itself = [entry for entry in OBSERVED["phone"] if entry["rule"] is None]
    assert [(entry["day"], entry["at"]) for entry in by_itself] == [
        (7, "22:55:14"),
        (10, "21:11:30"),
        (13, "02:54:31"),
        (14, "18:34:47"),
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
    assert SCENARIO.days == 15
    assert [f"{at:%d %H:%M}" for at in SCENARIO.lessons] == ["02 03:07"]
    # Two contacts that were no lesson, each a minute in which the app wrote its copy of the
    # user: woken at the first return (EV-0126, EV-0134), and at the one open (EV-0304).
    assert [f"{at:%d %H:%M}" for at in SCENARIO.contacts] == ["03 20:01", "15 03:11"]
    assert [f"{at:%d %H:%M}" for at in SCENARIO.opens] == ["15 03:11"]
    # The phone is back at the minutes of the six reconnects, and off again at the last
    # minute that was read.
    backs = [moment(r).replace(second=0) for r in OBSERVED["reconnects"]]
    assert len(backs) == 6
    assert [back for _, back in SCENARIO.off if back < SCENARIO.end] == backs
    assert SCENARIO.off[-1][0] == READ_UNTIL
    # After the fourth, the fifth and the sixth read the phone stayed on without a network, on
    # the real clock, for its own follow-up alarm: three spans of that kind, each from the minute
    # the network went off to the minute the phone was last read or powered off.
    unplugged = [f"{first:%d %H:%M} to {back:%d %H:%M}" for first, back in SCENARIO.offline]
    assert unplugged == ["12 21:26 to 12 23:00", "15 03:13 to 15 05:16", "16 18:49 to 16 20:18"]
    assert SCENARIO.offline[-1][1] == READ_UNTIL


def test_every_entry_of_the_observed_file_cites_evidence() -> None:
    entries = [*OBSERVED["sends"], *OBSERVED["phone"], *OBSERVED["reconnects"]]
    stated = [OBSERVED["reminder_base"], OBSERVED["open_write"]]
    assert all(entry["evidence"] for entry in [*entries, *stated])


# --- after the stop: the pause, one open, and two practice pushes a day later -------------------

# The two practice pushes of the fourteenth day. Each names the rule that stands for a push of
# its kind and that the scenario's stop keeps from firing.
RETURNED = [send for send in OBSERVED["sends"] if "stopped" in send]


def test_the_two_practice_pushes_after_the_open_have_no_rule() -> None:
    # No rule is built for the return (Q-085). Two readings fit the one install: the open ended
    # the pause, or the pause ended by itself with the reminder tied to the app's last write of
    # its user copy (EV-0309). So the file holds the two pushes as data, and each says which rule
    # the stop keeps from firing.
    assert [(send["day"], send["at"], send["stopped"]) for send in RETURNED] == [
        (14, "03:11:41", "R-PRACTICE-REMINDER"),
        (14, "16:04:52", "R-CHURN-PREVENTION-PUSH"),
    ]
    assert [send.get("churn_prevention", False) for send in RETURNED] == [False, True]
    for send in RETURNED:
        assert send["rule"] is None and send["gap"]
        assert (send["type"], send["sent"], send["resend_driver"]) == ("practice", 6, "client")
        assert send["stopped"] in {rule.id for rule in RULES.rules}
        assert not [e for e in EVENTS if e.rule == send["stopped"] and e.day >= 8]
    # Nothing else in the file names a stopped rule, and the simulator sends no push of the
    # server's after the stop notice to the end of the fifteen days.
    notice = next(e for e in EVENTS if e.rule == "R-REMINDER-STOP-NOTICE")
    assert not [
        e for e in EVENTS if e.kind == "notification" and e.at > notice.at and e.surface == "push"
    ]


def test_the_reminder_after_the_open_is_a_day_after_the_app_wrote_its_user_copy() -> None:
    # What both readings of the return share. The scenario's delay of 24 hours was read from the
    # contact of 2026-12-03, a write of the user copy after which three reminders came 24, 48
    # and 72 hours later (EV-0134). Twelve days on, the app wrote that copy again at the one
    # open (EV-0304), and the next reminder was first sent 24 hours and one second after the
    # write, by the file's time against Firebase's (EV-0309). So this is a second case of the
    # timing and no fit; one case more, on the same install.
    write = OBSERVED["open_write"]
    (reminder, flagged) = RETURNED
    delay = timedelta(hours=SCENARIO.profile["reminder_delay_hours"])
    assert delay == timedelta(hours=24)
    assert moment(reminder) - moment(write) == delay + timedelta(seconds=1)
    # Nothing held it: fed the observed sends, the distance rule finds no flagged send in the
    # 30 minutes before it, since that day's flagged push went out twelve hours later.
    flagged_sends = [at for send in WAITED if send.get("churn_prevention") for at in queue(send)]
    minutes = RULES.params["reminder_spacing_minutes"].value
    step = RULES.params["reminder_spacing_step_minutes"].value
    assert held(moment(write) + delay, flagged_sends, minutes, step) == moment(write) + delay
    # The scenario lists the open, and lists the minute of the write as a contact.
    (opened,) = SCENARIO.opens
    assert opened == moment(write).replace(second=0)
    assert opened in SCENARIO.contacts
    # It did not come at the old second: the evening base of the first week is 20:01:35, and
    # the flagged push came before the hours its rule's window was read from (16:21 to 17:34).
    assert OBSERVED["reminder_base"]["at"] == "20:01:35"
    assert moment(flagged) - moment(reminder) == timedelta(hours=12, minutes=53, seconds=11)


def test_with_the_stop_lifted_the_rules_give_the_reminder_and_not_the_flagged_pushes() -> None:
    # A what-if, and no rule: the install's scenario with a stop day past its end, so that the
    # practice rules run on. It shows what "the open lifts the stop, and nothing else changes"
    # would send from the open to the minute the network went off for the last time.
    lifted = replace(SCENARIO, profile={**SCENARIO.profile, "stop_after_days": SCENARIO.days})
    (opened,) = SCENARIO.opens
    read_to = SCENARIO.offline[-1][0]
    after = [e for e in simulate(lifted, RULES) if e.rule in PRACTICE and opened < e.at <= read_to]
    assert [(e.day, f"{e.at:%H:%M}", e.rule) for e in after] == [
        (13, "17:00", "R-CHURN-PREVENTION-PUSH"),
        (13, "18:32", "R-CHURN-PREVENTION-SECOND"),
        (14, "03:11", "R-PRACTICE-REMINDER"),
        (14, "17:00", "R-CHURN-PREVENTION-PUSH"),
        (14, "18:32", "R-CHURN-PREVENTION-SECOND"),
    ]
    (reminder, flagged) = RETURNED
    by_minute = {(e.day, f"{e.at:%H:%M}"): e for e in after}
    # The reminder: within a minute, from the contact's timing (the test above).
    assert abs(by_minute[14, "03:11"].at - moment(reminder)) <= timedelta(minutes=1)
    # The flagged push of the fourteenth day: 55 minutes before the stand-in 17:00, outside the
    # 40 minutes that held the seven of the first week.
    apart = by_minute[14, "17:00"].at - moment(flagged)
    assert apart == timedelta(minutes=55, seconds=8)
    first_week = [s for s in OBSERVED["sends"] if s["rule"] == "R-CHURN-PREVENTION-PUSH"]
    assert len(first_week) == 7 and {s["within_minutes"] for s in first_week} == {40}
    # And three the install did not receive: two on the day of the open, and a second flagged
    # push on the fourteenth day by 18:49, when the network went off (a later slot of its
    # half-hour grid is not excluded, EV-0309).
    received = {(send["day"], send["at"][:5]) for send in RETURNED}
    assert not received & {(13, "17:00"), (13, "18:32"), (14, "18:32")}
    assert f"{read_to:%d %H:%M}" == "16 18:49"
