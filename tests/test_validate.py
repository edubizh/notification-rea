from __future__ import annotations

import hashlib

import yaml

from nrea import evidence
from nrea.paths import RepoPaths
from nrea.validate import validate

from .conftest import REPO


def _write(path, doc):  # type: ignore[no-untyped-def]
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def _ev(id_: str, kind: str) -> dict[str, str]:
    return {
        "id": id_,
        "kind": kind,
        "title": f"title {id_}",
        "collected": "2026-12-01",
        "source": "https://example.com",
        "summary": "a summary of the thing",
    }


def _q(id_: str, **kw: object) -> dict[str, object]:
    base = {
        "id": id_,
        "question": "q?",
        "phase": "P1",
        "deliverable": "findings/x.md",
        "status": "open",
        "budget_slices": 2,
        "spent_slices": 0,
    }
    base.update(kw)
    return base


def test_real_repo_registries_are_valid() -> None:
    report = validate(RepoPaths(REPO), check_artifacts=False)
    assert report.ok, report.errors


def test_empty_registries_pass(repo: RepoPaths) -> None:
    assert validate(repo).ok


def test_unknown_evidence_reference_fails(repo: RepoPaths) -> None:
    _write(
        repo.notifications,
        {
            "version": 1,
            "notifications": [
                {
                    "id": "N-STREAK",
                    "name": "streak",
                    "surfaces": ["android_push"],
                    "delivery": "server_push",
                    "trigger": "t",
                    "confidence": "inferred",
                    "evidence": ["EV-0001"],
                }
            ],
        },
    )
    report = validate(repo)
    assert any("unknown evidence EV-0001" in e for e in report.errors)


def test_confidence_must_match_evidence_kind(repo: RepoPaths) -> None:
    _write(repo.evidence_index, {"version": 1, "evidence": [_ev("EV-0001", "publication")]})
    _write(
        repo.notifications,
        {
            "version": 1,
            "notifications": [
                {
                    "id": "N-STREAK",
                    "name": "streak",
                    "surfaces": ["android_push"],
                    "delivery": "server_push",
                    "trigger": "t",
                    "confidence": "confirmed",
                    "evidence": ["EV-0001"],
                }
            ],
        },
    )
    report = validate(repo)
    assert any("cannot support" in e for e in report.errors)
    # The same evidence is fine for a 'published' claim.
    doc = yaml.safe_load(repo.notifications.read_text())
    doc["notifications"][0]["confidence"] = "published"
    _write(repo.notifications, doc)
    assert validate(repo).ok


def test_duplicate_ids_fail(repo: RepoPaths) -> None:
    _write(
        repo.evidence_index,
        {"version": 1, "evidence": [_ev("EV-0001", "publication"), _ev("EV-0001", "publication")]},
    )
    assert any("duplicate id EV-0001" in e for e in validate(repo).errors)


def test_over_budget_question_fails(repo: RepoPaths) -> None:
    _write(repo.questions, {"version": 1, "questions": [_q("Q-001", spent_slices=3)]})
    assert any("over budget" in e for e in validate(repo).errors)
    _write(
        repo.questions,
        {
            "version": 1,
            "questions": [
                _q("Q-001", spent_slices=3, status="parked", parked_reason="cert pinning; see EV")
            ],
        },
    )
    assert validate(repo).ok


def test_answered_question_requires_answer_and_evidence(repo: RepoPaths) -> None:
    _write(repo.questions, {"version": 1, "questions": [_q("Q-001", status="answered")]})
    assert not validate(repo).ok


def test_asks_leads_to_must_resolve(repo: RepoPaths) -> None:
    _write(repo.evidence_index, {"version": 1, "evidence": [_ev("EV-0001", "screenshot")]})
    _write(
        repo.asks,
        {
            "version": 1,
            "asks": [
                {
                    "id": "A-PRIMER",
                    "platform": "android",
                    "asks_for": "pre_permission_primer",
                    "moment": "after lesson 1",
                    "confidence": "observed",
                    "evidence": ["EV-0001"],
                    "leads_to": ["A-OS-PERMISSION"],
                }
            ],
        },
    )
    assert any("leads_to unknown id A-OS-PERMISSION" in e for e in validate(repo).errors)


def test_artifact_hash_mismatch_detected(repo: RepoPaths) -> None:
    art = repo.workspace / "cap.txt"
    art.write_text("hello")
    entry = _ev("EV-0001", "traffic") | {
        "artifact": "workspace/cap.txt",
        "sha256": hashlib.sha256(b"other").hexdigest(),
    }
    _write(repo.evidence_index, {"version": 1, "evidence": [entry]})
    assert any("sha256 mismatch" in e for e in validate(repo).errors)
    assert validate(repo, check_artifacts=False).ok


def test_evidence_add_assigns_next_id_and_keeps_header(repo: RepoPaths) -> None:
    art = repo.workspace / "dump.txt"
    art.write_text("data")
    first = evidence.add(
        repo,
        kind="publication",
        title="KDD 2020 paper",
        source="https://example.com/paper",
        summary="bandit for reminders",
    )
    second = evidence.add(
        repo,
        kind="notification-log",
        title="dumpsys sample",
        source="emulator api34",
        summary="three duolingo notifications",
        artifact="workspace/dump.txt",
    )
    assert (first, second) == ("EV-0001", "EV-0002")
    text = repo.evidence_index.read_text()
    assert text.startswith("# header kept\n")
    doc = yaml.safe_load(text)
    assert doc["evidence"][1]["sha256"] == hashlib.sha256(b"data").hexdigest()
    assert validate(repo).ok


def test_concurrent_evidence_adds_do_not_lose_entries(repo: RepoPaths) -> None:
    from concurrent.futures import ThreadPoolExecutor

    def add_one(i: int) -> str:
        return evidence.add(
            repo,
            kind="publication",
            title=f"source number {i}",
            source=f"https://example.com/{i}",
            summary="concurrent add test",
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        ids = list(pool.map(add_one, range(24)))
    assert len(set(ids)) == 24
    doc = yaml.safe_load(repo.evidence_index.read_text())
    assert len(doc["evidence"]) == 24
    assert validate(repo).ok
