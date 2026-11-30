"""Schema + cross-reference validation for the evidence registry and findings catalogs.

Rules enforced beyond JSON Schema:
  * IDs are unique within each file.
  * Every cited ``EV-xxxx`` exists in ``evidence/index.yaml``.
  * Every cited ``Q-xxx`` exists in ``findings/questions.yaml``.
  * Every ``leads_to`` target in the ask catalog exists.
  * Confidence labels are backed by the right *kind* of evidence (see CONFIDENCE_KINDS).
  * Rabbit-hole guard: an open/in_progress question may not exceed its slice budget.
  * Evidence artifacts must live under workspace/ (schema) and, when present locally,
    match the recorded sha256.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from nrea import yamlio
from nrea.paths import RepoPaths

# Which evidence kinds can justify each confidence label.
CONFIDENCE_KINDS: dict[str, frozenset[str]] = {
    "confirmed": frozenset(
        {
            "apk-static",
            "apk-resource",
            "web-static",
            "web-runtime",
            "traffic",
            "notification-log",
            "rea-output",
        }
    ),
    "observed": frozenset(
        {
            "device-observation",
            "screenshot",
            "notification-log",
            "email",
            "manual-diary",
            "traffic",
            "web-runtime",
            "rea-output",
        }
    ),
    "published": frozenset({"publication"}),
    # Inferred claims still need *some* evidence that the inference is drawn from.
    "inferred": frozenset(
        {
            "publication",
            "apk-static",
            "apk-resource",
            "web-static",
            "web-runtime",
            "traffic",
            "device-observation",
            "screenshot",
            "notification-log",
            "email",
            "manual-diary",
            "rea-output",
        }
    ),
}


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


def _schema(paths: RepoPaths, name: str) -> Draft202012Validator:
    raw = json.loads((paths.schemas / f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(raw)
    return Draft202012Validator(raw, format_checker=FormatChecker())


def _check_schema(report: Report, label: str, validator: Draft202012Validator, doc: Any) -> bool:
    errs = sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    for err in errs:
        where = "/".join(str(p) for p in err.absolute_path) or "<root>"
        report.error(f"{label}: {where}: {err.message}")
    return not errs


def _dupes(report: Report, label: str, ids: Iterable[str]) -> None:
    for ident, count in Counter(ids).items():
        if count > 1:
            report.error(f"{label}: duplicate id {ident} ({count}x)")


def _load(report: Report, path: Path, label: str) -> Any | None:
    if not path.exists():
        report.error(f"{label}: missing file {path}")
        return None
    try:
        return yamlio.load(path)
    except Exception as exc:  # surface YAML syntax errors as validation errors
        report.error(f"{label}: cannot parse YAML: {exc}")
        return None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_citations(
    report: Report,
    label: str,
    item: dict[str, Any],
    evidence_kinds: dict[str, str],
    question_ids: set[str],
) -> None:
    ident = item.get("id", "?")
    cited = item.get("evidence", [])
    for ev in cited:
        if ev not in evidence_kinds:
            report.error(f"{label}: {ident} cites unknown evidence {ev}")
    for q in item.get("open_questions", []):
        if q not in question_ids:
            report.error(f"{label}: {ident} references unknown question {q}")
    confidence = item.get("confidence")
    if confidence and cited:
        allowed = CONFIDENCE_KINDS[confidence]
        kinds = {evidence_kinds[e] for e in cited if e in evidence_kinds}
        if kinds and not kinds & allowed:
            report.error(
                f"{label}: {ident} is '{confidence}' but its evidence kinds {sorted(kinds)} "
                f"cannot support that label (need one of {sorted(allowed)})"
            )


def validate(paths: RepoPaths, *, check_artifacts: bool = True) -> Report:
    report = Report()

    evidence_doc = _load(report, paths.evidence_index, "evidence")
    questions_doc = _load(report, paths.questions, "questions")
    notif_doc = _load(report, paths.notifications, "notifications")
    asks_doc = _load(report, paths.asks, "asks")

    evidence_kinds: dict[str, str] = {}
    if evidence_doc is not None and _check_schema(
        report, "evidence", _schema(paths, "evidence"), evidence_doc
    ):
        entries = evidence_doc["evidence"]
        _dupes(report, "evidence", (e["id"] for e in entries))
        evidence_kinds = {e["id"]: e["kind"] for e in entries}
        for entry in entries:
            artifact = entry.get("artifact")
            if not (check_artifacts and artifact):
                continue
            local = paths.root / artifact
            if not local.exists():
                report.warn(f"evidence: {entry['id']} artifact not present locally: {artifact}")
            elif "sha256" in entry and local.is_file() and _sha256(local) != entry["sha256"]:
                report.error(f"evidence: {entry['id']} sha256 mismatch for {artifact}")

    question_ids: set[str] = set()
    if questions_doc is not None and _check_schema(
        report, "questions", _schema(paths, "questions"), questions_doc
    ):
        qs = questions_doc["questions"]
        _dupes(report, "questions", (q["id"] for q in qs))
        question_ids = {q["id"] for q in qs}
        for q in qs:
            for ev in q.get("evidence", []):
                if ev not in evidence_kinds:
                    report.error(f"questions: {q['id']} cites unknown evidence {ev}")
            if q["status"] in {"open", "in_progress"} and q["spent_slices"] > q["budget_slices"]:
                report.error(
                    f"questions: {q['id']} is over budget ({q['spent_slices']}/"
                    f"{q['budget_slices']} slices) - park it, or raise the budget with a "
                    f"one-line justification in STATUS.md"
                )

    if notif_doc is not None and _check_schema(
        report, "notifications", _schema(paths, "notifications"), notif_doc
    ):
        items = notif_doc["notifications"]
        _dupes(report, "notifications", (n["id"] for n in items))
        for n in items:
            _check_citations(report, "notifications", n, evidence_kinds, question_ids)

    if asks_doc is not None and _check_schema(report, "asks", _schema(paths, "prompts"), asks_doc):
        items = asks_doc["asks"]
        _dupes(report, "asks", (a["id"] for a in items))
        known = {a["id"] for a in items}
        if notif_doc and isinstance(notif_doc.get("notifications"), list):
            known |= {n.get("id") for n in notif_doc["notifications"]}
        for a in items:
            _check_citations(report, "asks", a, evidence_kinds, question_ids)
            for target in a.get("leads_to", []):
                if target not in known:
                    report.error(f"asks: {a['id']} leads_to unknown id {target}")

    return report
