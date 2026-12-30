"""The simulator beside the real sends to our own install (Q-054, Q-055, Q-058, Q-070, Q-082,
Q-085, Q-088, Q-097).

``findings/sim/observed/q055-install.yaml`` lists what one install received from the server over
twenty-nine days, read from Firebase's send times (EV-0126, EV-0129, EV-0131, EV-0132, EV-0134,
EV-0243, EV-0259, EV-0302, EV-0309, EV-0321, EV-0322, EV-0372), and what the phone posted
(EV-0135, EV-0244, EV-0260, EV-0303, EV-0309, EV-0323, EV-0374).
``findings/sim/scenarios/q055-install.yaml`` is the same install as a scenario. The tests hold
six things:

* fed the observed send times, the delivery rules give the messages and the posts the phone saw;
* fed the observed sends of the churn-prevention pushes, the distance rule gives the minute of
  each evening's reminder;
* every observed send has its simulated event, as close as the file says, or the file says what
  the simulator has instead;
* the simulator sends nothing else in the hours that were read, except what the file lists;
* the count that ends the practice pushes runs from the last contact (``contact_moves_stop``,
  Q-088). With it the published seven days give the days of both of the install's stop notices
  (their hour stays a named disagreement) and the practice pushes of its second week, a day
  after one open without a lesson. The switch is one
  of at least two readings of that install (EV-0322), which give the same sends on these days;
* the one come-back push, of the type ``reactivation``, lies thirteen days to the second after
  the app's last write of its user copy, and ``R-REACTIVATION-PUSH`` gives its day and its
  minute (Q-097). The rule was read from this push and from the web account's, so that is a fit.

A disagreement is written into the file, so a rule change that removes one fails here until the
file is brought along.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from itertools import pairwise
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


def _minute(stated: dict[str, Any]) -> datetime:
    day = SCENARIO.start + timedelta(days=stated["day"])
    return datetime.combine(day, datetime.strptime(stated["at"], "%H:%M").time())


# The last minute to which the server's sends were read, and the minute the phone was powered
# off after that read.
READ_UNTIL = _minute(OBSERVED["read_until"])
PHONE_UNTIL = _minute(OBSERVED["phone_until"])
# The kinds the server sent again and again to a phone that was off: the practice pushes, the
# streak savers, the stop notices (EV-0259, EV-0322) and the come-back push (EV-0372). A silent
# push and each of the three campaign pushes were received once (EV-0243, EV-0259, EV-0302,
# EV-0372).
REPEATED = ("practice", "streak_saver", "passive_aggressive", "reactivation")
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
    assert len(WAITED) == 52
    assert sum(send["type"] in REPEATED for send in WAITED) == 35
    for send in WAITED:
        assert len(queue(send)) == send["sent"], f"{send['at']} on day {send['day']}"
    # Of the 35 of a repeated kind, 34 were received six times, the come-back push among them
    # (EV-0372), and one, the reminder of 2026-12-06, five times.
    assert sorted(s["sent"] for s in WAITED if s["type"] in REPEATED) == [5, *[6] * 34]


def test_each_stop_notice_was_repeated_like_a_practice_push() -> None:
    # Six sends on the ladder to the phone that was off, under the type passive_aggressive
    # (EV-0259, EV-0322). The ladder was read from practice pushes and streak savers, so the
    # first notice tests it, and the second a second time.
    first, second = [send for send in OBSERVED["sends"] if send["type"] == "passive_aggressive"]
    assert (first["day"], first["at"], first["sent"]) == (8, "19:01:35", 6)
    assert (second["day"], second["at"], second["sent"]) == (20, "02:11:40", 6)
    assert len(queue(first)) == len(queue(second)) == 6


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


def test_the_seventh_reconnect_brings_ten_practice_pushes_and_the_second_notice() -> None:
    # Sixty-six messages for eleven pushes, each on the ladder with six sends: two practice
    # pushes for each of five days and the second stop notice (EV-0321). No two ladders lie
    # closer than nine hours, so the posting rule gives one post each, and the phone posted
    # eleven (EV-0323). A rule of one post for each notification would give the same eleven, so
    # this tests little. No silent push waited, where each read since 2026-12-12 had brought one
    # or two.
    seventh = OBSERVED["reconnects"][6]
    assert (seventh["day"], seventh["messages"], seventh["posts"]) == (23, 66, 11)
    assert [len(sent) for sent in waiting_at(seventh, silent=False)] == [6] * 11
    assert posts(waiting_at(seventh, silent=False)) == [1] * 11
    assert waiting_at(seventh, silent=True) == []
    firsts = sorted(sent[0] for sent in waiting_at(seventh, silent=False))
    assert min(b - a for a, b in pairwise(firsts)) > timedelta(hours=9)


def test_the_eighth_reconnect_brings_the_come_back_push_and_a_campaign_push() -> None:
    # Seven messages for two pushes: one push of the type reactivation on the ladder, six sends,
    # and a campaign push of the type notify_promo, received once; no practice push, no stop
    # notice and no silent push (EV-0372). The phone posted each of the two once and dropped the
    # five later copies of the first (EV-0374), which is what the posting rule gives.
    eighth = OBSERVED["reconnects"][7]
    assert (eighth["day"], eighth["messages"], eighth["posts"]) == (28, 7, 2)
    assert [len(sent) for sent in waiting_at(eighth, silent=False)] == [6, 1]
    assert posts(waiting_at(eighth, silent=False)) == [1, 1]
    assert waiting_at(eighth, silent=True) == []
    waited = [send["type"] for send in WAITED if reconnect_after(moment(send)) == moment(eighth)]
    assert waited == ["reactivation", "notify_promo"]


def test_the_come_back_push_lies_thirteen_days_after_the_write_of_the_user_copy() -> None:
    # First sent at 03:11:40 on 2026-12-28: thirteen days to the second after the app's last
    # write of its user copy, at the one open without a lesson, and six days and an hour after
    # the first send of the second stop notice (EV-0372, EV-0322). The six reminders without the
    # flag of the second week had each come whole days and at most five seconds after the same
    # write (EV-0309, EV-0321), so the push is in the reminder's slot.
    [push] = [send for send in OBSERVED["sends"] if send["type"] == "reactivation"]
    write = moment(OBSERVED["open_write"])
    assert moment(push) - write == timedelta(days=13)
    assert push["rule"] == "R-REACTIVATION-PUSH" and "simulated" not in push
    notices = [send for send in OBSERVED["sends"] if send["type"] == "passive_aggressive"]
    assert moment(push) - moment(notices[1]) == timedelta(days=6, hours=1)
    # The rule fires once in the scenario, on that day, at the minute of the contact.
    fired = [e for e in EVENTS if e.rule == "R-REACTIVATION-PUSH"]
    assert [(e.day, f"{e.at:%H:%M}") for e in fired] == [(26, "03:11")]
    assert fired[0].delivery is not None and fired[0].delivery.sends == 6
    # Between the second notice and the push the install received no practice push, and the
    # scenario sends none: its count of days runs from the contact of the thirteenth day, and
    # the read of the twenty-third day was no contact in it (EV-0372, EV-0374).
    between = range(notices[1]["day"] + 1, push["day"])
    assert [s for s in OBSERVED["sends"] if s["day"] in between] == []
    assert [e for e in EVENTS if e.rule in PRACTICE and e.day > notices[1]["day"]] == []
    # In the first pause the thirteenth day of the count from the first write was 2026-12-16;
    # the open of 12-15 came before it, and no come-back push was received then (EV-0302,
    # EV-0309).
    first_count = moment(OBSERVED["first_write"]) + timedelta(days=13)
    assert first_count > write and f"{first_count:%m-%d}" == "12-16"


def test_the_observed_file_counts_what_the_findings_count() -> None:
    # 230 messages over twenty-nine days: 69 by 2026-12-06, 64 at the reconnect of 2026-12-09, 7
    # at that of 2026-12-12, 3 at that of 2026-12-15, 14 at that of 2026-12-16, 66 at that of
    # 2026-12-25 and 7 at that of 2026-12-30 (findings/longitudinal/README.md).
    sends = OBSERVED["sends"]
    assert sum(send["sent"] for send in sends) == 230
    assert [r["messages"] for r in OBSERVED["reconnects"]] == [12, 53, 64, 7, 3, 14, 66, 7]
    assert sum(send["type"] == "practice" for send in sends) == 30
    assert sum(send.get("churn_prevention", False) for send in sends) == 17
    assert sum(send["type"] == "streak_saver" for send in sends) == 3
    assert sum(send["type"] == RE_POST for send in sends) == 12
    assert sum(send["type"] == "year_in_review" for send in sends) == 2
    assert sum(send["type"] == "passive_aggressive" for send in sends) == 2
    assert sum(send["type"] == "reactivation" for send in sends) == 1
    assert sum(send["type"] == "notify_promo" for send in sends) == 1
    # One silent push of the kind the build does not name on each of 2026-12-12 to 12-16, and
    # none received with a later send time (EV-0321).
    silent = [send["day"] for send in sends if send["type"] == "silent_tracking_push"]
    assert silent == [10, 11, 12, 13, 14]


def test_the_file_sorts_its_sends_into_matched_disagreeing_and_unruled() -> None:
    # The counts that findings/sim/README.md gives: 38 of 56 within the stated distance, ten
    # named disagreements, eight sends without a rule. Of the twenty sends from the eleventh
    # day on, twelve practice pushes and the second notice have a rule since the count that ends
    # them runs from the contact, and the come-back push has one since Q-097; four silent pushes
    # and the second and third campaign push have none (the fifth silent push is on the tenth
    # day).
    sends = OBSERVED["sends"]
    unruled = [send for send in sends if send["rule"] is None]
    disagreeing = [send for send in sends if "simulated" in send]
    matched = [send for send in sends if send["rule"] is not None and "simulated" not in send]
    assert (len(sends), len(matched), len(disagreeing), len(unruled)) == (56, 38, 10, 8)
    late = [send for send in sends if send["day"] > 10]
    assert len(late) == 20
    assert [send["type"] for send in late if send["rule"] is not None].count("practice") == 12
    assert [send["type"] for send in late if send["rule"] is not None].count("reactivation") == 1
    assert [send["type"] for send in late if send["rule"] is None] == [
        "silent_tracking_push",
        "silent_tracking_push",
        "year_in_review",
        "silent_tracking_push",
        "silent_tracking_push",
        "notify_promo",
    ]
    by_rule = {rule: sum(send["rule"] == rule for send in matched) for rule in RULES_MATCHED}
    assert by_rule == RULES_MATCHED
    by_rule = {rule: sum(send["rule"] == rule for send in disagreeing) for rule in RULES_APART}
    assert by_rule == RULES_APART


# How many observed sends each rule matches within the stated distance. Six of the eleven
# reminders and four of the eleven first flagged pushes are those of the second week; the one
# come-back push is the rule's own source.
RULES_MATCHED = {
    "R-PRACTICE-REMINDER": 11,
    "R-CHURN-PREVENTION-PUSH": 11,
    "R-CHURN-PREVENTION-SECOND": 4,
    "R-SERVER-REPOST-PRACTICE": 9,
    "R-SERVER-REPOST-STREAK-SAVER": 2,
    "R-REACTIVATION-PUSH": 1,
}
# The named disagreements, by rule: the streak saver's hour on three evenings and its re-post,
# two evenings on which the stand-in minute of the second churn-prevention push holds the
# reminder otherwise than the install's push did, two afternoons of the second week on which the
# flagged push lay more than 40 minutes from its stand-in hour, and the hour of each stop notice.
RULES_APART = {
    "R-STREAK-SAVER": 3,
    "R-SERVER-REPOST-STREAK-SAVER": 1,
    "R-PRACTICE-REMINDER": 2,
    "R-CHURN-PREVENTION-PUSH": 2,
    "R-REMINDER-STOP-NOTICE": 2,
}


def _with_the_stop_counted_from_lessons_alone() -> list[Event]:
    """The install's scenario under the rule set with ``contact_moves_stop`` off."""
    switch = replace(RULES.params["contact_moves_stop"], value=False)
    return simulate(SCENARIO, replace(RULES, params={**RULES.params, "contact_moves_stop": switch}))


def test_the_seventh_day_is_matched_because_the_stop_counts_from_the_contact() -> None:
    # The published seven days are the rule set's value, and the scenario states no stop day of
    # its own. The count runs from the contact of the first day, so the seventh day without a
    # lesson is the sixth of the count, and its three pushes have their rules: none of that
    # day's sends is a disagreement or without a rule.
    assert RULES.params["stop_after_days"].value == 7
    assert "stop_after_days" not in SCENARIO.profile
    assert RULES.params["contact_moves_stop"].value is True
    assert RULES.params["contact_moves_stop"].confidence == "inferred"
    seventh = [send for send in OBSERVED["sends"] if send["day"] == 7]
    assert [send["rule"] for send in seventh] == [
        "R-CHURN-PREVENTION-PUSH",
        "R-CHURN-PREVENTION-SECOND",
        "R-PRACTICE-REMINDER",
    ]
    assert not [send for send in seventh if "simulated" in send]
    # Counted from the lesson alone, the same seven days put the notice on the seventh day, a
    # day before the install's, send no practice push on that day, and send nothing after it.
    alone = _with_the_stop_counted_from_lessons_alone()
    assert [e.day for e in alone if e.rule == "R-REMINDER-STOP-NOTICE"] == [7]
    assert max(e.day for e in alone if e.rule in PRACTICE) == 6


def test_each_stop_notice_is_on_its_day_and_an_hour_from_the_simulated_minute() -> None:
    # The days come from the count: the seventh day after each contact, which is the eighth and
    # the twentieth day without a lesson. The hour does not: the simulator sends a notice at the
    # reminder's minute, and the install's two were each first sent an hour before the
    # reminders' second (EV-0259, EV-0322).
    notices = [e for e in EVENTS if e.rule == "R-REMINDER-STOP-NOTICE"]
    seen = [send for send in OBSERVED["sends"] if send["rule"] == "R-REMINDER-STOP-NOTICE"]
    assert [(e.day, f"{e.at:%H:%M}") for e in notices] == [(8, "20:01"), (20, "03:11")]
    assert [(send["day"], send["simulated"]) for send in seen] == [(8, "20:01"), (20, "03:11")]
    apart = [notice.at - moment(send) for notice, send in zip(notices, seen, strict=True)]
    assert apart == [timedelta(minutes=59, seconds=25), timedelta(minutes=59, seconds=20)]
    # Between the first notice and the day after the contact of the thirteenth day the simulator
    # sends no practice push, and the install received none with a send time in those five days
    # and eight hours (EV-0259, EV-0302, EV-0309).
    assert not [e for e in EVENTS if e.rule in PRACTICE and 8 <= e.day <= 13]
    later = [s for s in OBSERVED["sends"] if s["type"] == "practice" and s["day"] > 7]
    assert (later[0]["day"], later[0]["at"]) == (14, "03:11:41")
    assert moment(later[0]) - moment(seen[0]) == timedelta(days=5, hours=8, minutes=10, seconds=6)
    # After the second notice the simulator sends no push of the three practice rules to the end
    # of the scenario (its silent re-posts of the twenty-third day are another rule's). Of what
    # the install received, two pushes were first sent after that notice's first send, neither
    # of the type practice: the come-back push, six days on, and a campaign push (EV-0321,
    # EV-0372).
    assert not [e for e in EVENTS if e.rule in PRACTICE and e.day >= 20]
    after = [s["type"] for s in OBSERVED["sends"] if moment(s) > moment(seen[1])]
    assert after == ["reactivation", "notify_promo"]


# The rules that send a push of the type practice.
PRACTICE = ("R-PRACTICE-REMINDER", "R-CHURN-PREVENTION-PUSH", "R-CHURN-PREVENTION-SECOND")


def test_the_payloads_left_the_one_hour_copy_to_the_phone_from_the_seventh_day_on() -> None:
    # Every push with words from the seventh day on but one said `client`: the three practice
    # pushes of that day, the stop notice, the second campaign push, the twelve practice pushes
    # after the open, the second notice and the come-back push (EV-0243, EV-0259, EV-0302,
    # EV-0309, EV-0321, EV-0373). The silent pushes carry no such key (EV-0302), and neither does
    # the third campaign push, of the type notify_promo (EV-0373).
    by_client = [send for send in OBSERVED["sends"] if send.get("resend_driver") == "client"]
    assert [(send["day"], send["type"]) for send in by_client] == [
        *[(7, "practice")] * 3,
        (8, "passive_aggressive"),
        (12, "year_in_review"),
        *[(day, "practice") for day in range(14, 20) for _ in range(2)],
        (20, "passive_aggressive"),
        (26, "reactivation"),
    ]
    assert all("resend_driver" not in send for send in OBSERVED["sends"] if send["day"] < 7)
    with_words = [s for s in OBSERVED["sends"] if s["day"] >= 7 and s["type"] not in SILENT]
    assert [(s["day"], s["type"]) for s in with_words if s not in by_client] == [
        (27, "notify_promo")
    ]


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
        (14, "07:35:16"),
        (27, "16:56:28"),  # the third campaign push, of a New Year campaign
    ]
    # The phone's own one-hour follow-up, for the practice pushes of the seventh day, the stop
    # notice, the second campaign push, the flagged push of the fourteenth day, the last
    # practice push and the second notice at the seventh reconnect, and the come-back push and
    # the third campaign push at the eighth: the scenario keeps the server's re-post on, so its
    # phone sets none.
    by_itself = [entry for entry in OBSERVED["phone"] if entry["rule"] is None]
    assert [(entry["day"], entry["at"]) for entry in by_itself] == [
        (7, "22:55:14"),
        (10, "21:11:30"),
        (13, "02:54:31"),
        (14, "18:34:47"),
        (23, "12:02:01"),
        (28, "00:33:52"),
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


def test_the_server_re_posts_after_three_returns_are_listed_as_not_seen() -> None:
    # The scenario's one switch keeps the server's re-post on, so an hour after the return of
    # 2026-12-09 the simulator sends a silent re-post for each of the nine practice pushes that
    # arrived, an hour after that of 12-16 one for each of three, and an hour after that of
    # 12-25 one for each of fifteen. The install's queues held none (EV-0259, EV-0321, EV-0372).
    late = [n for n in OBSERVED["not_seen"] if n["rule"] == "R-SERVER-REPOST-PRACTICE"]
    assert [(n["day"], n["at"], n["count"]) for n in late] == [
        (7, "23:55", 9),
        (14, "19:34", 3),
        (23, "13:01", 15),
    ]
    for day, count in ((7, 9), (14, 3), (23, 15)):
        sent = [e for e in EVENTS if e.rule == "R-SERVER-REPOST-PRACTICE" and e.day == day]
        assert len(sent) == count
        assert all(e.delivery and e.delivery.sends == 1 and e.delivery.posts == 0 for e in sent)
    # After the last read the simulator sends nothing: no rule follows the come-back push.
    unread = [e for e in EVENTS if e.kind == "notification" and e.at > READ_UNTIL]
    assert unread == []


def test_the_second_flagged_push_did_not_come_back_with_the_first() -> None:
    # The rule sends a second flagged push on every day on which the streak is lost and the
    # practice pushes run: the fourth to seventh day, where the install received one each
    # (EV-0134, EV-0243), and the fourteenth to nineteenth, where it received none (EV-0309,
    # EV-0321). So, by what was received, a lost streak alone did not bring it on this install
    # (our reading; what it needs is not known); the rule is left as it was read from the first
    # week, and the six are listed as not seen.
    second = [e for e in EVENTS if e.rule == "R-CHURN-PREVENTION-SECOND"]
    assert [e.day for e in second] == [4, 5, 6, 7, 14, 15, 16, 17, 18, 19]
    received = [s["day"] for s in OBSERVED["sends"] if s["rule"] == "R-CHURN-PREVENTION-SECOND"]
    assert received == [4, 5, 6, 7]
    missing = [n for n in OBSERVED["not_seen"] if n["rule"] == "R-CHURN-PREVENTION-SECOND"]
    assert sorted((n["day"], n["at"]) for n in missing) == [(d, "18:32") for d in range(14, 20)]
    # One flagged push a day in the second week, where the last four days of the first had two.
    flagged = [s["day"] for s in OBSERVED["sends"] if s.get("churn_prevention")]
    assert [flagged.count(day) for day in range(14, 20)] == [1] * 6
    assert [flagged.count(day) for day in range(4, 8)] == [2] * 4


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
    assert SCENARIO.days == 29
    assert [f"{at:%d %H:%M}" for at in SCENARIO.lessons] == ["02 03:07"]
    # Two contacts that were no lesson, each a minute in which the app wrote its copy of the
    # user: woken at the first return (EV-0126, EV-0134), and at the one open (EV-0304).
    assert [f"{at:%d %H:%M}" for at in SCENARIO.contacts] == ["03 20:01", "15 03:11"]
    assert [f"{at:%d %H:%M}" for at in SCENARIO.opens] == ["15 03:11"]
    writes = [moment(OBSERVED["first_write"]), moment(OBSERVED["open_write"])]
    assert [write.replace(second=0) for write in writes] == list(SCENARIO.contacts)
    # The phone is back at the minutes of the eight reconnects, and off again at the minute it
    # was powered off after the last read. Neither the read of 2026-12-25 nor that of 12-30 is a
    # contact: the app's user copy kept its write time of 12-15 through both (EV-0374).
    backs = [moment(r).replace(second=0) for r in OBSERVED["reconnects"]]
    assert len(backs) == 8
    assert [back for _, back in SCENARIO.off if back < SCENARIO.end] == backs
    assert SCENARIO.off[-1][0] == PHONE_UNTIL
    # After the fourth to the eighth read the phone stayed on without a network, on the real
    # clock, for its own follow-up alarms: five spans of that kind, each from the minute the
    # network went off to the minute the phone was last read or powered off.
    unplugged = [f"{first:%d %H:%M} to {back:%d %H:%M}" for first, back in SCENARIO.offline]
    assert unplugged == [
        "12 21:26 to 12 23:00",
        "15 03:13 to 15 05:16",
        "16 18:49 to 16 20:18",
        "25 12:16 to 25 13:22",
        "30 00:48 to 30 02:16",
    ]
    # The server's sends were read to the minute the network went off for the last time.
    assert SCENARIO.offline[-1] == (READ_UNTIL, PHONE_UNTIL)


def test_every_entry_of_the_observed_file_cites_evidence() -> None:
    entries = [*OBSERVED["sends"], *OBSERVED["phone"], *OBSERVED["reconnects"]]
    stated = [OBSERVED["reminder_base"], OBSERVED["first_write"], OBSERVED["open_write"]]
    assert all(entry["evidence"] for entry in [*entries, *stated])


# --- after the first stop: the pause, one open, a second week and a second notice ---------------

# The practice pushes of the fourteenth to nineteenth day: one without the churn-prevention flag
# and one with it on each day (EV-0309, EV-0321).
SECOND_WEEK = [s for s in OBSERVED["sends"] if s["type"] == "practice" and 14 <= s["day"] <= 19]
MORNINGS = [send for send in SECOND_WEEK if not send.get("churn_prevention")]
AFTERNOONS = [send for send in SECOND_WEEK if send.get("churn_prevention")]


def test_the_second_week_has_its_rules_once_the_stop_counts_from_the_contact() -> None:
    # Q-085 had left the two practice pushes of the fourteenth day without a rule. With the
    # count that ends the practice pushes running from the contact of the thirteenth day, the
    # twelve of the second week have the rules the first week's have. That the contact is what
    # the count runs from is one of at least two readings of this install (EV-0322); on these
    # days the other gives the same sends.
    assert len(SECOND_WEEK) == 12 and len(MORNINGS) == len(AFTERNOONS) == 6
    assert {send["rule"] for send in MORNINGS} == {"R-PRACTICE-REMINDER"}
    assert {send["rule"] for send in AFTERNOONS} == {"R-CHURN-PREVENTION-PUSH"}
    for send in SECOND_WEEK:
        assert (send["sent"], send["resend_driver"]) == (6, "client")
    # No practice push on the day of the contact itself: the count starts again at 0 there,
    # and the install received none with a send time on that day (EV-0309).
    assert not [e for e in EVENTS if e.rule in PRACTICE and e.day == 13]
    assert not [s for s in OBSERVED["sends"] if s["type"] == "practice" and s["day"] == 13]
    # Every event of the second week says that its count ran from a contact.
    sent = [e for e in EVENTS if e.rule in (*PRACTICE, "R-REMINDER-STOP-NOTICE") and e.day >= 14]
    assert len(sent) == 6 * 3 + 1
    assert all(("contact_moves_stop", "inferred") in e.assumes for e in sent)
    # Counted from the lesson alone, the rule set sends none of them.
    alone = _with_the_stop_counted_from_lessons_alone()
    assert not [e for e in alone if e.kind == "notification" and e.surface == "push" and e.day > 7]


def test_each_reminder_after_the_open_is_whole_days_after_the_write_of_the_user_copy() -> None:
    # What both readings of the return share. The scenario's delay of 24 hours was read from the
    # contact of 2026-12-03, a write of the user copy after which three reminders came 24, 48
    # and 72 hours later (EV-0134). Twelve days on, the app wrote that copy again at the one
    # open (EV-0304), and the next six reminders were first sent one to six days after the
    # write, each within five seconds, by the file's time against Firebase's (EV-0309, EV-0321).
    # The delay was not set from these, so they are six more cases of the timing and no fit, on
    # the same install.
    write = moment(OBSERVED["open_write"])
    delay = timedelta(hours=SCENARIO.profile["reminder_delay_hours"])
    assert delay == timedelta(hours=24)
    late = [moment(send) - (write + delay * n) for n, send in enumerate(MORNINGS, start=1)]
    assert [gap.total_seconds() for gap in late] == [1, 1, 0, 4, 0, 1]
    # Nothing held them: fed the observed sends, the distance rule finds no flagged send in the
    # 30 minutes before any of the six, since each day's flagged push went out hours later.
    flagged_sends = [at for send in WAITED if send.get("churn_prevention") for at in queue(send)]
    minutes = RULES.params["reminder_spacing_minutes"].value
    step = RULES.params["reminder_spacing_step_minutes"].value
    for n in range(1, 7):
        assert held(write + delay * n, flagged_sends, minutes, step) == write + delay * n
    # The scenario lists the open, and lists the minute of the write as a contact.
    (opened,) = SCENARIO.opens
    assert opened == write.replace(second=0)
    assert opened in SCENARIO.contacts
    # None came at the old second: the evening base of the first week is 20:01:35.
    assert OBSERVED["reminder_base"]["at"] == "20:01:35"
    # The flagged push followed its morning's reminder by 12 hours 53 minutes to 14 hours 39
    # minutes, at no fixed time: between 16:04:52 and 17:50:38.
    after = [moment(b) - moment(a) for a, b in zip(MORNINGS, AFTERNOONS, strict=True)]
    assert min(after) == timedelta(hours=12, minutes=53, seconds=11)
    assert max(after) == timedelta(hours=14, minutes=38, seconds=58)
    assert sorted(send["at"] for send in AFTERNOONS)[::5] == ["16:04:52", "17:50:38"]


def test_both_notices_lie_seven_days_less_an_hour_after_a_write_of_the_user_copy() -> None:
    # The observation behind the switch (EV-0322): each notice was first sent 6 days and 23
    # hours after the app last wrote its copy of the user, the first after the write of
    # 2026-12-03 and the second after that of 12-15, to the second in this file's times. In
    # calendar days each lies on the seventh day after its write, which is what the count from
    # the contact gives with the published seven days.
    first, second = [s for s in OBSERVED["sends"] if s["rule"] == "R-REMINDER-STOP-NOTICE"]
    writes = [OBSERVED["first_write"], OBSERVED["open_write"]]
    week_less_an_hour = timedelta(days=7) - timedelta(hours=1)
    apart = [moment(n) - moment(w) for n, w in zip((first, second), writes, strict=True)]
    assert apart == [week_less_an_hour + timedelta(seconds=1), week_less_an_hour]
    assert [n["day"] - w["day"] for n, w in zip((first, second), writes, strict=True)] == [7, 7]
    assert RULES.params["stop_after_days"].value == 7
    # The same dates under the other reading that EV-0322 names: six days less an hour after
    # the first reminder at the reminders' current second. It gives both notices as well, since
    # that reminder comes 24 hours after the write, so these two do not part here.
    firsts = [
        next(s for s in OBSERVED["sends"] if s["rule"] == "R-PRACTICE-REMINDER" and s["day"] == d)
        for d in (2, 14)
    ]
    from_reminder = [moment(n) - moment(r) for n, r in zip((first, second), firsts, strict=True)]
    six_less_an_hour = timedelta(days=6) - timedelta(hours=1)
    assert from_reminder == [six_less_an_hour, six_less_an_hour - timedelta(seconds=1)]
    # Counts that fail the second notice: from the one lesson it is the twentieth day, where
    # the first notice came on the eighth; and the practice pushes first sent between each write
    # and its notice number 16 and 12 (EV-0322).
    (lesson,) = SCENARIO.lessons
    assert [(moment(n).date() - lesson.date()).days for n in (first, second)] == [8, 20]
    practice = [moment(s) for s in OBSERVED["sends"] if s["type"] == "practice"]
    between = [
        sum(moment(w) < at < moment(n) for at in practice)
        for n, w in zip((first, second), writes, strict=True)
    ]
    assert between == [16, 12]


def test_the_flagged_push_of_the_second_week_lies_up_to_55_minutes_from_its_stand_in() -> None:
    # The rule's 17:00 is a stand-in for an hour that moved. The first week's seven flagged
    # pushes of this rule lay within 40 minutes of it; of the second week's six, four did, and
    # two lay 55 and 51 minutes away, which the file names as disagreements.
    stand_in = RULES.params["churn_prevention_time"].value
    assert stand_in == "17:00"
    away_by = [
        round(abs(moment(s) - moment({"day": s["day"], "at": stand_in})) / timedelta(minutes=1))
        for s in AFTERNOONS
    ]
    assert away_by == [55, 16, 51, 34, 18, 3]
    assert [("simulated" in s, s.get("within_minutes")) for s in AFTERNOONS] == [
        (True, None),
        (False, 40),
        (True, None),
        (False, 40),
        (False, 40),
        (False, 40),
    ]
    first_week = [
        s for s in OBSERVED["sends"] if s["rule"] == "R-CHURN-PREVENTION-PUSH" and s["day"] < 8
    ]
    assert len(first_week) == 7 and {s["within_minutes"] for s in first_week} == {40}
