"""The simulator beside the offline clock runs (Q-042, Q-050).

Each ``findings/sim/observed/clock-run-*.yaml`` lists what one install's phone did by itself with
no network, as the clock runs saw it (EV-0137, EV-0145 to EV-0151). The scenario of the same id is
that install, with the phone on and no network from the snapshot's minute. For every file the tests
hold:

* the phone posts nothing while it has no network, and nothing the server sends arrives;
* every observed icon that names a rule has its simulated event, as close as the file says, or the
  file says what the simulator has instead;
* the simulator has the phone do nothing else in the hours that were read, except what the file
  lists, and nothing at all where the phone held no alarm;
* whatever the simulator does not model says why, and every entry cites evidence that exists.

A disagreement is written into the file, so a rule change that removes one fails here until the
file is brought along.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

import pytest

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.model import Event, Scenario

from .conftest import REPO

PATHS = RepoPaths(REPO)
OBSERVED = sorted((PATHS.sim_rules.parent / "observed").glob("clock-run-*.yaml"))
# The sections of a file that list what the simulator does not model, entry by entry.
UNMODELED = ("screens", "shade", "jobs")


@dataclass(frozen=True)
class Run:
    observed: dict[str, Any]
    scenario: Scenario
    events: list[Event]

    def moment(self, entry: dict[str, Any]) -> datetime:
        day = self.scenario.start + timedelta(days=entry["day"])
        return datetime.combine(day, datetime.strptime(entry["at"], "%H:%M").time())

    @property
    def cut_off(self) -> datetime:
        return self.moment(self.observed["cut_off"])

    @property
    def read_until(self) -> datetime:
        return self.moment(self.observed["read_until"])

    @property
    def in_the_run(self) -> list[Event]:
        """What the simulator has in the hours the run covered, the user's own rows left out."""
        first, last = self.cut_off, self.read_until
        return [e for e in self.events if e.kind != "user" and first <= e.at <= last]

    @property
    def decided_by_the_phone(self) -> list[Event]:
        return [e for e in self.in_the_run if e.decided_by == "client"]

    def pair(self) -> tuple[list[tuple[dict[str, Any], Event]], list[Event]]:
        """Each observed entry that names a rule with its simulated event, and what is left over."""
        left = list(self.decided_by_the_phone)
        pairs = []
        for entry in self.observed["phone"]:
            if entry["rule"] is None:
                continue
            candidates = [e for e in left if e.rule == entry["rule"] and e.day == entry["day"]]
            assert candidates, f"no simulated {entry['rule']} on day {entry['day']} ({entry['at']})"
            nearest = min(candidates, key=lambda e: abs(e.at - self.moment(entry)))
            left.remove(nearest)
            pairs.append((entry, nearest))
        return pairs, left


def _load(path: Any) -> Run:
    observed: dict[str, Any] = yamlio.load(path)
    scenario, _, events = files.simulate_scenario(PATHS, observed["scenario"])
    return Run(observed=observed, scenario=scenario, events=events)


RUNS = {path.stem: _load(path) for path in OBSERVED}


@pytest.fixture(params=sorted(RUNS))
def run(request: pytest.FixtureRequest) -> Run:
    return RUNS[request.param]


def test_each_clock_run_is_set_beside_its_scenario() -> None:
    assert sorted(RUNS) == ["clock-run-no-install", "clock-run-pilot", "clock-run-tap"]
    assert all(run.observed["scenario"] == name for name, run in RUNS.items())


def test_the_scenario_is_the_install_cut_off_from_the_network_to_the_end(run: Run) -> None:
    assert run.scenario.platform == "android"
    assert run.scenario.start == date.fromisoformat(run.observed["start"])
    assert run.scenario.offline[-1] == (run.cut_off, run.scenario.end)
    assert run.scenario.end > run.read_until


def test_the_phone_posts_nothing_while_it_has_no_network(run: Run) -> None:
    # A push the phone posts itself has no delivery to wait for; one of the server's waits.
    posted = [e for e in run.in_the_run if e.surface in ("push", "local") and e.delivery is None]
    assert [(e.day, f"{e.at:%H:%M}", e.rule) for e in posted] == []
    assert run.observed["posts"]["count"] == 0


def test_nothing_the_server_sends_arrives_in_the_run(run: Run) -> None:
    pushes = [e for e in run.in_the_run if e.surface == "push"]
    assert all(e.delivery is not None and e.delivery.arrived is None for e in pushes)


def test_every_observed_icon_has_its_simulated_event_or_a_named_disagreement(run: Run) -> None:
    pairs, _ = run.pair()
    for entry, event in pairs:
        where = f"{entry['rule']} on day {entry['day']}, observed at {entry['at']}"
        if "simulated" in entry:
            assert f"{event.at:%H:%M}" == entry["simulated"], where
            assert entry["gap"], where
            assert abs(event.at - run.moment(entry)) > timedelta(minutes=1), f"{where}: no gap"
        else:
            allowed = timedelta(minutes=entry.get("within_minutes", 1))
            assert abs(event.at - run.moment(entry)) <= allowed, where


def test_the_simulated_phone_does_nothing_else_in_the_hours_that_were_read(run: Run) -> None:
    _, left = run.pair()
    extra = sorted((e.day, f"{e.at:%H:%M}", e.rule) for e in left)
    listed = sorted((n["day"], n["at"], n["rule"]) for n in run.observed["not_seen"])
    assert extra == listed
    assert all(n["why"] for n in run.observed["not_seen"])


def test_where_the_phone_held_no_alarm_the_simulated_phone_does_nothing(run: Run) -> None:
    assert run.observed["quiet"], "every run so far ended its icon chain"
    for span in run.observed["quiet"]:
        first, last = run.moment(span["from"]), run.moment(span["to"])
        assert first < last
        inside = [e for e in run.decided_by_the_phone if first < e.at < last]
        assert [(e.day, f"{e.at:%H:%M}", e.rule) for e in inside] == []


def test_the_counts_of_each_file(run: Run) -> None:
    """Guards the files against an entry dropped by mistake: (paired, without a rule, not seen)."""
    expected = {
        "clock-run-pilot": (13, 1, 1),
        "clock-run-tap": (8, 0, 0),
        "clock-run-no-install": (16, 0, 0),
    }
    pairs, _ = run.pair()
    unruled = [e for e in run.observed["phone"] if e["rule"] is None]
    counts = (len(pairs), len(unruled), len(run.observed["not_seen"]))
    assert counts == expected[run.observed["scenario"]]


def test_an_observation_without_a_rule_says_why(run: Run) -> None:
    unruled = [e for e in run.observed["phone"] if e["rule"] is None]
    unruled += [e for section in UNMODELED for e in run.observed.get(section, ())]
    assert all(e["rule"] is None and e["gap"] for e in unruled)
    assert run.observed["back_to_default"]["gap"]
    if "widget" in run.observed:
        assert run.observed["widget"]["gap"]


def test_every_entry_cites_evidence_that_exists(run: Run) -> None:
    known = {e["id"] for e in yamlio.load(PATHS.evidence_index)["evidence"]}
    entries = [
        run.observed["posts"],
        run.observed["back_to_default"],
        *run.observed["phone"],
        *run.observed["quiet"],
        *[e for section in UNMODELED for e in run.observed.get(section, ())],
        *run.observed.get("widget", {}).get("cards", ()),
    ]
    for entry in entries:
        assert entry["evidence"], entry
        assert set(entry["evidence"]) <= known, entry["evidence"]


def test_the_back_to_default_days_fall_inside_the_run(run: Run) -> None:
    first, last = run.cut_off.date(), run.read_until.date()
    days = [run.scenario.start + timedelta(days=d) for d in run.observed["back_to_default"]["days"]]
    assert all(first <= day <= last for day in days)
