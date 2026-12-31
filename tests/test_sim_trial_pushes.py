"""The two trial web users' pushes, as data beside the rules (Q-099).

Two users without an account, each in its own browser profile of the web watch, are on record
with six pushes: three practice pushes of 2026-12-14 and 2026-12-15 (EV-0289, EV-0290, EV-0314),
one campaign push of 2026-12-29 (EV-0370) and, on 2026-12-30, one push each of the type
``continuous_resurrection`` whose tracking fields name a day offset of 21 (EV-0382).
``findings/sim/observed/web-trial-pushes.yaml`` lists them with the send time each payload
names. No scenario follows a trial web user, and the rule set has no rule for a twenty-first
day, so the file is data and the tests hold three things:

* the file lists those six pushes and no other;
* every day offset a payload names is the count of whole days from the browser-history visit
  that began the profile's last walk to the push's send field, which lies one or two seconds
  later in the day: that the field counts from that visit is our reading of seven stamps;
* the rule set gives a user who stays away one come-back push, on the thirteenth day, and
  nothing of that entry on the twenty-first: a disagreement with these two pushes that the file
  names, with the reason no rule was built.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim import files
from nrea.sim.engine import simulate
from nrea.sim.model import Scenario

from .conftest import REPO

PATHS = RepoPaths(REPO)
RULES = files.load_ruleset(PATHS)
TRIAL: dict[str, Any] = yamlio.load(PATHS.sim_rules.parent / "observed" / "web-trial-pushes.yaml")
PROFILES: dict[str, dict[str, Any]] = {p["id"]: p for p in TRIAL["profiles"]}
COMEBACK = "N-COMEBACK-PUSHES"
KIND = "continuous_resurrection"


def stamp(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def test_the_file_holds_the_six_pushes_the_two_profiles_are_on_record_with() -> None:
    listed = {
        name: [(p["type"], p.get("day_offset"), p["sent"]) for p in profile["pushes"]]
        for name, profile in PROFILES.items()
    }
    assert listed == {
        "onb1": [
            ("practice", 5, "2026-12-14T22:03:35Z"),
            ("practice", 6, "2026-12-15T22:03:35Z"),
            ("notify_promo", None, "2026-12-29T17:39:41Z"),
            (KIND, 21, "2026-12-30T22:03:35Z"),
        ],
        "q024b": [
            ("practice", 6, "2026-12-15T22:34:40Z"),
            (KIND, 21, "2026-12-30T22:34:39Z"),
        ],
    }
    cited = {ev for profile in PROFILES.values() for p in profile["pushes"] for ev in p["evidence"]}
    assert cited == {"EV-0289", "EV-0290", "EV-0314", "EV-0370", "EV-0382"}


def test_each_day_offset_counts_whole_days_from_the_visit_that_began_the_walk() -> None:
    counted = 0
    for profile in PROFILES.values():
        began = stamp(profile["walk_began"])
        for push in profile["pushes"]:
            if push.get("day_offset") is None:
                continue
            over = stamp(push["sent"]) - began - timedelta(days=push["day_offset"])
            assert timedelta(seconds=1) <= over <= timedelta(seconds=2), (profile["id"], push)
            counted += 1
    # Five pushes name a day offset; the campaign push names none (EV-0370).
    assert counted == 5


def test_the_two_come_back_pushes_lie_21_days_and_a_second_after_each_walk_began() -> None:
    received_after = {}
    for name, profile in PROFILES.items():
        [push] = [p for p in profile["pushes"] if p["type"] == KIND]
        assert stamp(push["sent"]) - stamp(profile["walk_began"]) == timedelta(days=21, seconds=1)
        assert push["evidence"] == ["EV-0382"]
        [delivery] = push["received"]
        received_after[name] = (
            delivery["retry_count"],
            stamp(delivery["at"]) - stamp(push["sent"]),
        )
    # The first was received in the second after its send field; the second an hour and two
    # seconds after its own, as a third send, with the Mac asleep at the first (EV-0382).
    assert received_after == {
        "onb1": (0, timedelta(seconds=1)),
        "q024b": (2, timedelta(hours=1, seconds=2)),
    }


def test_the_rule_set_has_no_push_for_the_twenty_first_day() -> None:
    away = Scenario.from_dict(
        {
            "id": "stays-away",
            "title": "A user who stays away",
            "platform": "android",
            "start": "2026-01-05",
            "days": 30,
            "install_at": "07:50",
            "lessons": [{"day": 0, "at": "08:00"}],
            "profile": {"push_permission": True, "smart_scheduling": True},
        }
    )
    events = simulate(away, RULES)
    assert [e.day for e in events if e.emits == COMEBACK] == [13]
    assert [e.rule for e in events if e.day == 21 and e.surface == "push"] == []
    # The file says so, and why: the pushes went to two trial users on the web, no account of
    # ours has reached its twenty-first day, and the read that can test a rule is Q-098's.
    held = TRIAL["no_rule"]
    assert (held["day_offset"], held["type"]) == (21, KIND)
    assert "Q-098" in held["why"]
