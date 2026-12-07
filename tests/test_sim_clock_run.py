"""The simulator beside the clock-run pilot: three days of one install with no network (Q-050).

``findings/sim/observed/clock-run-pilot.yaml`` lists what the phone did by itself in the pilot
(EV-0136, EV-0137). ``findings/sim/scenarios/clock-run-pilot.yaml`` is the same install as a
scenario, with the phone on and no network from the snapshot's minute. The tests hold three things:

* the phone posts nothing while it has no network, and nothing the server sends arrives;
* every observed change of the icon has its simulated event, as close as the file says, or the
  file says what the simulator has instead;
* the simulator has the phone do nothing else in the hours that were read, except what the file
  lists.

A disagreement is written into the file, so a rule change that removes one fails here until the
file is brought along.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.model import Event

from .conftest import REPO

PATHS = RepoPaths(REPO)
OBSERVED: dict[str, Any] = yamlio.load(PATHS.sim_rules.parent / "observed" / "clock-run-pilot.yaml")
SCENARIO, RULES, EVENTS = files.simulate_scenario(PATHS, OBSERVED["scenario"])


def moment(entry: dict[str, Any]) -> datetime:
    day = SCENARIO.start + timedelta(days=entry["day"])
    return datetime.combine(day, datetime.strptime(entry["at"], "%H:%M").time())


CUT_OFF = moment(OBSERVED["cut_off"])
READ_UNTIL = moment(OBSERVED["read_until"])
# What the simulator has in the hours the run covered, user and phone context rows left out.
IN_THE_RUN = [e for e in EVENTS if e.kind != "user" and CUT_OFF <= e.at <= READ_UNTIL]


def pair() -> tuple[list[tuple[dict[str, Any], Event]], list[Event]]:
    """Each observed entry that names a rule with its simulated event, and what is left over."""
    left = [e for e in IN_THE_RUN if e.decided_by == "client"]
    pairs = []
    for entry in OBSERVED["phone"]:
        if entry["rule"] is None:
            continue
        candidates = [e for e in left if e.rule == entry["rule"] and e.day == entry["day"]]
        assert candidates, f"no simulated {entry['rule']} on day {entry['day']} for {entry['at']}"
        nearest = min(candidates, key=lambda e: abs(e.at - moment(entry)))
        left.remove(nearest)
        pairs.append((entry, nearest))
    return pairs, left


def test_the_scenario_is_the_install_as_the_snapshot_holds_it() -> None:
    assert SCENARIO.platform == "android"
    assert f"{SCENARIO.start:%Y-%m-%d}" == OBSERVED["start"]
    assert [f"{at:%d %H:%M}" for at in SCENARIO.lessons] == ["02 03:07"]
    assert SCENARIO.offline == ((CUT_OFF, SCENARIO.end),)
    assert SCENARIO.end > READ_UNTIL


def test_the_phone_posts_nothing_while_it_has_no_network() -> None:
    # A push the phone posts itself has no delivery to wait for; one of the server's waits.
    posted = [e for e in IN_THE_RUN if e.surface == "push" and e.delivery is None]
    assert [(e.day, f"{e.at:%H:%M}", e.rule) for e in posted] == []
    assert OBSERVED["posts"]["count"] == 0


def test_nothing_the_server_sends_arrives_in_the_run() -> None:
    pushes = [e for e in IN_THE_RUN if e.surface == "push"]
    assert pushes, "the scenario's server sends nothing: the test would hold nothing"
    assert all(e.delivery is not None and e.delivery.arrived is None for e in pushes)


def test_every_observed_icon_has_its_simulated_event_or_a_named_disagreement() -> None:
    pairs, _ = pair()
    assert len(pairs) == 3
    for entry, event in pairs:
        where = f"{entry['rule']} on day {entry['day']}, observed at {entry['at']}"
        if "simulated" in entry:
            assert f"{event.at:%H:%M}" == entry["simulated"], where
            assert entry["gap"], where
            assert abs(event.at - moment(entry)) > timedelta(minutes=1), f"{where}: no gap left"
        else:
            allowed = timedelta(minutes=entry.get("within_minutes", 1))
            assert abs(event.at - moment(entry)) <= allowed, where


def test_an_observation_without_a_rule_says_why() -> None:
    unruled = [e for e in [*OBSERVED["phone"], *OBSERVED["shade"]] if e["rule"] is None]
    assert [(e.get("day"), e.get("at")) for e in unruled] == [
        (3, "01:54"),
        (4, "01:44"),
        (4, "22:00"),
        (None, None),  # the shade: the simulator keeps none
    ]
    assert all(e["gap"] for e in unruled)


def test_the_simulated_phone_does_nothing_else_in_the_hours_that_were_read() -> None:
    _, left = pair()
    extra = sorted((e.day, f"{e.at:%H:%M}", e.rule) for e in left)
    listed = sorted((n["day"], n["at"], n["rule"]) for n in OBSERVED["not_seen"])
    assert extra == listed
    assert all(n["why"] for n in OBSERVED["not_seen"])


def test_every_entry_of_the_observed_file_cites_evidence() -> None:
    assert OBSERVED["posts"]["evidence"]
    assert all(entry["evidence"] for entry in [*OBSERVED["phone"], *OBSERVED["shade"]])
