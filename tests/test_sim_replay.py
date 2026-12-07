"""The simulator beside the real sends to our own install (Q-054, Q-055).

``findings/sim/observed/q055-install.yaml`` lists what the server sent to one install over five
days, read from Firebase's send times (EV-0126, EV-0129, EV-0131, EV-0132, EV-0134), and what the
phone posted (EV-0135). ``findings/sim/scenarios/q055-install.yaml`` is the same install as a
scenario. The tests hold three things:

* fed the observed send times, the delivery rules give the messages and the posts the phone saw;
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
from nrea.sim.delivery import posts, send_times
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


def moment(entry: dict[str, Any]) -> datetime:
    """An entry's day and its time, which has seconds where Firebase gave them."""
    clock = entry["at"] if len(entry["at"]) == 8 else entry["at"] + ":00"
    day = SCENARIO.start + timedelta(days=entry["day"])
    return datetime.combine(day, datetime.strptime(clock, "%H:%M:%S").time())


def simulated(rule: str, day: int, surfaces: tuple[str, ...]) -> list[Event]:
    return [
        e
        for e in EVENTS
        if e.rule == rule and e.day == day and e.surface in surfaces and e.at <= READ_UNTIL
    ]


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


# In these five days a push had more than one send exactly when the phone was off for it.
WAITED = sorted((send for send in OBSERVED["sends"] if send["sent"] > 1), key=lambda s: moment(s))


def reconnect_after(first: datetime) -> datetime:
    return min(moment(r) for r in OBSERVED["reconnects"] if moment(r) > first)


def queue(send: dict[str, Any]) -> tuple[datetime, ...]:
    """The sends the server's ladder gives a push, from its observed first send to its receipt."""
    first = moment(send)
    return send_times(first, LADDER, reconnect_after(first), SCENARIO.end)


def waiting_at(reconnect: dict[str, Any]) -> list[tuple[datetime, ...]]:
    """The sends of every notification that waited for this reconnect."""
    back = moment(reconnect)
    return [queue(send) for send in WAITED if reconnect_after(moment(send)) == back]


def test_the_ladder_gives_each_observed_push_the_number_of_sends_it_had() -> None:
    assert len(WAITED) == 11
    for send in WAITED:
        assert len(queue(send)) == send["sent"], f"{send['at']} on day {send['day']}"


def test_fed_the_observed_sends_the_phone_gets_the_messages_it_got() -> None:
    for reconnect in OBSERVED["reconnects"]:
        assert sum(len(queue) for queue in waiting_at(reconnect)) == reconnect["messages"]


def test_fed_the_observed_sends_the_phone_posts_what_it_posted() -> None:
    for reconnect in OBSERVED["reconnects"]:
        assert sum(posts(waiting_at(reconnect))) == reconnect["posts"]


def test_the_observed_file_counts_what_the_findings_count() -> None:
    # 69 messages for 12 notifications and three silent re-posts (findings/longitudinal/README.md).
    sends = OBSERVED["sends"]
    assert sum(send["sent"] for send in sends) == 69
    assert sum(send["type"] == "practice" for send in sends) == 9
    assert sum(send["type"] == "streak_saver" for send in sends) == 3
    assert sum(send["type"] == "remove_and_resend_silent" for send in sends) == 3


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
            assert sends == entry["sent"], f"{entry['rule']} on day {entry['day']}"


def test_an_observed_send_without_a_rule_says_why() -> None:
    unruled = [send for send in OBSERVED["sends"] if send["rule"] is None]
    assert [(send["day"], send["at"]) for send in unruled] == [(4, "18:02:03")]
    assert all(send["gap"] for send in unruled)


def test_the_simulator_sends_nothing_else_in_the_hours_that_were_read() -> None:
    _, left = pair()
    extra = sorted((e.day, f"{e.at:%H:%M}", e.rule) for e in left)
    listed = sorted((n["day"], n["at"], n["rule"]) for n in OBSERVED["not_seen"])
    assert extra == listed
    assert all(n["why"] for n in OBSERVED["not_seen"])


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
    # The phone is back at the minutes of the two reconnects.
    backs = [moment(r).replace(second=0) for r in OBSERVED["reconnects"]]
    assert [back for _, back in SCENARIO.off if back < SCENARIO.end] == backs


def test_every_entry_of_the_observed_file_cites_evidence() -> None:
    entries = [*OBSERVED["sends"], *OBSERVED["phone"], *OBSERVED["reconnects"]]
    assert all(entry["evidence"] for entry in entries)
