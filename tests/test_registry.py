"""The evidence registry spans several files, so that none grows past the guard's size limit."""

from __future__ import annotations

from typing import Any

import pytest
import yaml

from nrea import evidence, guard, registry, yamlio
from nrea.cli import main
from nrea.paths import RepoPaths
from nrea.validate import validate

ENTRY: dict[str, Any] = {
    "kind": "publication",
    "source": "https://example.com",
    "summary": "s" * 900,
}
SMALL = 3000  # bytes: about three of the entries above


def fill(repo: RepoPaths, count: int) -> list[str]:
    return [evidence.add(repo, title=f"Paper {i}", **ENTRY) for i in range(count)]


def ids(repo: RepoPaths) -> list[str]:
    return [str(e["id"]) for e in registry.entries(repo)]


def numbered(first: int, last: int) -> list[str]:
    return [f"EV-{n:04d}" for n in range(first, last + 1)]


def test_with_no_parts_the_registry_is_the_open_file(repo: RepoPaths) -> None:
    fill(repo, 3)
    assert registry.parts(repo) == []
    assert registry.files(repo) == [repo.evidence_index]
    assert ids(repo) == numbered(1, 3)


def test_rotating_moves_the_oldest_entries_into_parts_named_for_them(repo: RepoPaths) -> None:
    # 2026-12-09: evidence/index.yaml reached 524,806 bytes with 245 entries. The guard refuses a
    # tracked file above 512 KiB, and it does not scan such a file's content, so the registry is
    # split and the guard stays as it is.
    fill(repo, 10)
    made = registry.rotate(repo, limit=SMALL)
    assert made == registry.parts(repo)
    assert made[0].name.startswith("part-0001-")
    assert ids(repo) == numbered(1, 10)
    for path in registry.files(repo):
        assert path.stat().st_size <= SMALL, path.name
    assert repo.evidence_index.read_text().startswith("# header kept\n")
    first = yamlio.load(made[0])
    assert first["version"] == 1
    assert made[0].name == f"part-0001-{int(first['evidence'][-1]['id'][3:]):04d}.yaml"


def test_rotating_under_the_limit_changes_nothing(repo: RepoPaths) -> None:
    fill(repo, 3)
    before = repo.evidence_index.read_text()
    assert registry.rotate(repo, limit=1_000_000) == []
    assert repo.evidence_index.read_text() == before


def test_an_entry_larger_than_the_limit_still_leaves_the_open_file(repo: RepoPaths) -> None:
    fill(repo, 2)
    registry.rotate(repo, limit=500)
    assert ids(repo) == numbered(1, 2)
    assert len(registry.parts(repo)) == 2
    assert yamlio.load(repo.evidence_index)["evidence"] == []


def test_the_next_id_follows_the_parts(repo: RepoPaths) -> None:
    fill(repo, 6)
    registry.rotate(repo, limit=SMALL)
    assert evidence.add(repo, title="Later", **ENTRY) == "EV-0007"
    assert ids(repo) == numbered(1, 7)


def test_adding_rotates_by_itself(repo: RepoPaths, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry, "PART_BYTES", SMALL)
    fill(repo, 9)
    assert registry.parts(repo)
    assert ids(repo) == numbered(1, 9)
    for path in registry.files(repo):
        assert path.stat().st_size <= SMALL, path.name


def test_an_amendment_rewrites_the_part_that_holds_the_entry(repo: RepoPaths) -> None:
    fill(repo, 6)
    part = registry.rotate(repo, limit=SMALL)[0]
    open_before = repo.evidence_index.read_text()
    evidence.amend(repo, "EV-0001", summary="amended on 2026-12-09: shorter")
    assert yamlio.load(part)["evidence"][0]["summary"] == "amended on 2026-12-09: shorter"
    assert repo.evidence_index.read_text() == open_before
    assert ids(repo) == numbered(1, 6)


def test_an_amendment_of_an_unknown_id_is_refused(repo: RepoPaths) -> None:
    fill(repo, 6)
    registry.rotate(repo, limit=SMALL)
    with pytest.raises(ValueError, match="EV-0099"):
        evidence.amend(repo, "EV-0099", summary="x")


def test_a_citation_of_an_entry_in_a_part_validates(repo: RepoPaths) -> None:
    fill(repo, 6)
    registry.rotate(repo, limit=SMALL)
    assert "EV-0001" not in repo.evidence_index.read_text()
    notification = {
        "id": "N-STREAK",
        "name": "streak",
        "surfaces": ["android_push"],
        "delivery": "server_push",
        "trigger": "t",
        "confidence": "published",
        "evidence": ["EV-0001"],
    }
    repo.notifications.write_text(
        yaml.safe_dump({"version": 1, "notifications": [notification]}, sort_keys=False)
    )
    report = validate(repo)
    assert report.ok, report.errors


def test_a_broken_part_fails_validation(repo: RepoPaths) -> None:
    fill(repo, 6)
    part = registry.rotate(repo, limit=SMALL)[0]
    doc = yamlio.load(part)
    doc["evidence"][0]["title"] = "x" * 161
    yamlio.dump(part, doc)
    report = validate(repo)
    assert any("title" in e and part.name in e for e in report.errors), report.errors


def test_the_same_id_in_two_files_fails_validation(repo: RepoPaths) -> None:
    fill(repo, 6)
    part = registry.rotate(repo, limit=SMALL)[0]
    doc = yamlio.load(repo.evidence_index)
    doc["evidence"].append(yamlio.load(part)["evidence"][0])
    yamlio.dump(repo.evidence_index, doc)
    report = validate(repo)
    assert any("duplicate id EV-0001" in e for e in report.errors), report.errors


def test_the_cli_rotates_and_says_what_it_made(
    repo: RepoPaths, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    fill(repo, 6)
    monkeypatch.chdir(repo.root)
    assert main(["evidence", "rotate", "--limit", str(SMALL)]) == 0
    out = capsys.readouterr().out
    assert "part-0001-" in out
    assert ids(repo) == numbered(1, 6)


def test_the_real_registry_fits_the_guard() -> None:
    from .conftest import REPO

    paths = RepoPaths(REPO)
    for path in registry.files(paths):
        assert path.stat().st_size <= guard.MAX_BYTES, path.name
    found = ids(paths)
    assert found == sorted(found)
    assert len(found) == len(set(found))
