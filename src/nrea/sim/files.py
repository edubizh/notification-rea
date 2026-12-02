"""Load the simulator's data from the repo and write its generated files back.

Rules: ``findings/sim/rules.yaml``. Scenarios: ``findings/sim/scenarios/<id>.yaml``. The matrix:
``findings/sim/matrix.yaml``. Transcripts: ``findings/longitudinal/transcripts/<id>.md``, and the
matrix's reading: ``findings/longitudinal/matrix.md``.
"""

from __future__ import annotations

from pathlib import Path

from nrea import yamlio
from nrea.paths import RepoPaths
from nrea.sim.engine import simulate
from nrea.sim.matrix import Matrix, document
from nrea.sim.model import Event, RuleSet, Scenario
from nrea.sim.transcript import render


def load_ruleset(paths: RepoPaths) -> RuleSet:
    return RuleSet.from_dict(yamlio.load(paths.sim_rules))


def load_matrix(paths: RepoPaths) -> Matrix:
    return Matrix.from_dict(yamlio.load(paths.sim_matrix))


def render_matrix(paths: RepoPaths) -> str:
    return document(load_matrix(paths), load_ruleset(paths), load_scenarios(paths))


def write_matrix(paths: RepoPaths) -> Path:
    paths.matrix.parent.mkdir(parents=True, exist_ok=True)
    paths.matrix.write_text(render_matrix(paths), encoding="utf-8")
    return paths.matrix


def load_scenarios(paths: RepoPaths) -> dict[str, Scenario]:
    """Every scenario in the repo, by id, in id order."""
    return {
        path.stem: Scenario.from_dict(yamlio.load(path))
        for path in sorted(paths.sim_scenarios.glob("*.yaml"))
    }


def catalog_names(paths: RepoPaths) -> dict[str, str]:
    """Readable names for notification ids. Ask ids describe themselves and have no name field."""
    return {n["id"]: n["name"] for n in yamlio.load(paths.notifications)["notifications"]}


def simulate_scenario(paths: RepoPaths, scenario_id: str) -> tuple[Scenario, RuleSet, list[Event]]:
    scenario = load_scenarios(paths)[scenario_id]
    ruleset = load_ruleset(paths)
    return scenario, ruleset, simulate(scenario, ruleset)


def simulate_all(paths: RepoPaths) -> list[tuple[Scenario, list[Event]]]:
    """Every scenario in the repo with its simulated timeline."""
    ruleset = load_ruleset(paths)
    return [(scenario, simulate(scenario, ruleset)) for scenario in load_scenarios(paths).values()]


def render_scenario(paths: RepoPaths, scenario_id: str) -> str:
    scenario, ruleset, events = simulate_scenario(paths, scenario_id)
    return render(scenario, ruleset, events, names=catalog_names(paths))


def write_transcripts(paths: RepoPaths) -> list[Path]:
    """Regenerate the transcript of every scenario. Returns the files written."""
    paths.transcripts.mkdir(parents=True, exist_ok=True)
    written = []
    for scenario_id in load_scenarios(paths):
        path = paths.transcripts / f"{scenario_id}.md"
        path.write_text(render_scenario(paths, scenario_id), encoding="utf-8")
        written.append(path)
    return written
