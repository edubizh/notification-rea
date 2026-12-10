"""``nrea`` command line.

validate | guard | status | evidence add | sanitize-har | notif-log | clock-next | clock-brief
| push-script | sim list | sim run | sim lifecycle | sim matrix
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from nrea import (
    clockrun,
    evidence,
    guard,
    notiflog,
    pushdeliver,
    sanitize,
    savedfields,
    status,
    validate,
)
from nrea.paths import RepoPaths
from nrea.sim import files as sim_files
from nrea.sim import lifecycle as sim_lifecycle


def _cmd_validate(args: argparse.Namespace) -> int:
    paths = RepoPaths.discover()
    report = validate.validate(paths, check_artifacts=not args.no_artifacts)
    for w in report.warnings:
        print(f"warning: {w}", file=sys.stderr)
    for e in report.errors:
        print(f"error: {e}", file=sys.stderr)
    print("validate: OK" if report.ok else f"validate: {len(report.errors)} error(s)")
    return 0 if report.ok else 1


def _cmd_guard(args: argparse.Namespace) -> int:
    paths = RepoPaths.discover()
    if args.files:
        rels = [Path(f).resolve().relative_to(paths.root).as_posix() for f in args.files]
    elif args.all:
        rels = guard.tracked_files(paths.root)
    else:
        rels = guard.staged_files(paths.root)
    violations = guard.check_files(paths.root, rels)
    for v in violations:
        print(f"guard: {v}", file=sys.stderr)
    if violations:
        print(
            "guard: BLOCKED - see docs/04-evidence-standard.md#what-may-be-committed",
            file=sys.stderr,
        )
        return 1
    print(f"guard: OK ({len(rels)} file(s) checked)")
    return 0


def _cmd_status(_: argparse.Namespace) -> int:
    print(status.summary(RepoPaths.discover()), end="")
    return 0


def _cmd_evidence_add(args: argparse.Namespace) -> int:
    paths = RepoPaths.discover()
    excerpt = Path(args.excerpt_file).read_text(encoding="utf-8") if args.excerpt_file else None
    try:
        new_id = evidence.add(
            paths,
            kind=args.kind,
            title=args.title,
            source=args.source,
            summary=args.summary,
            platform=args.platform,
            app_version=args.app_version,
            artifact=args.artifact,
            excerpt=excerpt,
            collected_by=args.by,
        )
    except ValueError as refused:
        print(f"error: {refused}", file=sys.stderr)
        return 1
    print(new_id)
    report = validate.validate(paths, check_artifacts=False)
    if not report.ok:
        for e in report.errors:
            print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def _cmd_evidence_rotate(args: argparse.Namespace) -> int:
    paths = RepoPaths.discover()
    try:
        made = evidence.rotate(paths, limit=args.limit)
    except (ValueError, OSError) as refused:
        print(f"error: {refused}", file=sys.stderr)
        return 1
    for part in made:
        print(f"wrote {part.relative_to(paths.root)}")
    if not made:
        print("nothing to rotate: the open file is under the limit")
    report = validate.validate(paths, check_artifacts=False)
    for e in report.errors:
        print(f"error: {e}", file=sys.stderr)
    return 0 if report.ok else 1


def _cmd_evidence_amend(args: argparse.Namespace) -> int:
    paths = RepoPaths.discover()
    try:
        summary = (
            Path(args.summary_file).read_text(encoding="utf-8").strip()
            if args.summary_file
            else None
        )
        evidence.amend(paths, args.id, summary=summary, title=args.title, artifact=args.artifact)
    except (ValueError, OSError) as refused:
        print(f"error: {refused}", file=sys.stderr)
        return 1
    print(f"{args.id} amended")
    report = validate.validate(paths, check_artifacts=False)
    if not report.ok:
        for e in report.errors:
            print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def _cmd_sanitize(args: argparse.Namespace) -> int:
    count = sanitize.sanitize_har_file(Path(args.src), Path(args.dst), args.literal or [])
    print(f"sanitize-har: {count} redaction(s) -> {args.dst}")
    return 0


def _cmd_notiflog(args: argparse.Namespace) -> int:
    events = notiflog.merge_dumps([Path(p) for p in args.dumps], args.package)
    out = notiflog.to_jsonl(events)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(out, encoding="utf-8")
        print(f"notif-log: {len(events)} event(s) -> {args.out}")
    else:
        sys.stdout.write(out)
    return 0


def _cmd_clock_next(args: argparse.Namespace) -> int:
    """Print `<epoch> TAB <label> TAB <reason>` for the stepper; exit 1 if nothing is ahead."""
    try:
        schedule = clockrun.read_folder(Path(args.dump))
    except ValueError as err:
        print(f"clock-next: {args.dump}: {err}", file=sys.stderr)
        return 2
    for alarm in clockrun.out_of_reach(schedule):
        print(f"note: alarm {alarm.tag} counts time since boot; no hop reaches it", file=sys.stderr)
    stop = clockrun.next_stop(schedule)
    if stop is None:
        print("no stop ahead: no alarm window ends and no job comes due", file=sys.stderr)
        return 1
    print(f"{stop.at}\t{stop.label}\t{stop.reason}")
    return 0


def _cmd_clock_brief(args: argparse.Namespace) -> int:
    try:
        print("\n".join(clockrun.brief(Path(args.dump))))
    except ValueError as err:
        print(f"clock-brief: {args.dump}: {err}", file=sys.stderr)
        return 2
    return 0


def _cmd_saved_fields(args: argparse.Namespace) -> int:
    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"saved-fields: {args.folder} is not a folder", file=sys.stderr)
        return 2
    print(savedfields.render(folder, everything=args.all))
    return 0


def _cmd_push_script(args: argparse.Namespace) -> int:
    """Print the device script for one payload of ours (ADR 0005); the user id stays off stderr."""
    try:
        payload = pushdeliver.load(Path(args.file), args.type, args.variant)
        uid = Path(args.uid_file).read_text().strip() if args.uid_file else None
        script = pushdeliver.device_script(
            payload,
            sender=args.sender,
            message_id=args.message_id,
            sent_ms=args.sent_ms,
            priority=args.priority,
            uid=uid,
        )
    except (pushdeliver.PayloadError, OSError) as err:
        print(f"push-script: {err}", file=sys.stderr)
        return 2
    sys.stdout.write(script)
    return 0


def _cmd_push_kinds(args: argparse.Namespace) -> int:
    """Print `<kind> TAB <number of variants>` for each entry of a spec list, in its order."""
    try:
        listed = pushdeliver.kinds(Path(args.file))
    except (pushdeliver.PayloadError, OSError) as err:
        print(f"push-kinds: {err}", file=sys.stderr)
        return 2
    for kind, variants in listed:
        print(f"{kind}\t{variants}")
    return 0


def _cmd_sim_list(_: argparse.Namespace) -> int:
    for scenario_id, scenario in sim_files.load_scenarios(RepoPaths.discover()).items():
        print(f"{scenario_id}\t{scenario.platform}\t{scenario.days} days\t{scenario.title}")
    return 0


def _cmd_sim_run(args: argparse.Namespace) -> int:
    paths = RepoPaths.discover()
    known = sim_files.load_scenarios(paths)
    if args.all == bool(args.scenario):
        print("sim run: give one scenario id, or --all", file=sys.stderr)
        return 1
    if not args.all and args.scenario not in known:
        print(f"sim run: unknown scenario {args.scenario!r}", file=sys.stderr)
        print(f"sim run: known scenarios: {', '.join(known)}", file=sys.stderr)
        return 1
    if args.all and args.write:
        for path in sim_files.write_transcripts(paths):
            print(f"sim: wrote {path.relative_to(paths.root).as_posix()}")
        return 0
    for scenario_id in known if args.all else [args.scenario]:
        text = sim_files.render_scenario(paths, scenario_id)
        if args.write:
            path = paths.transcripts / f"{scenario_id}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"sim: wrote {path.relative_to(paths.root).as_posix()}")
        else:
            sys.stdout.write(text)
    return 0


def _cmd_sim_lifecycle(args: argparse.Namespace) -> int:
    paths = RepoPaths.discover()
    text = sim_lifecycle.render_lifecycle(paths)
    if args.write:
        paths.lifecycle.parent.mkdir(parents=True, exist_ok=True)
        paths.lifecycle.write_text(text, encoding="utf-8")
        print(f"sim: wrote {paths.lifecycle.relative_to(paths.root).as_posix()}")
    else:
        sys.stdout.write(text)
    return 0


def _cmd_sim_matrix(args: argparse.Namespace) -> int:
    paths = RepoPaths.discover()
    if args.write:
        path = sim_files.write_matrix(paths)
        print(f"sim: wrote {path.relative_to(paths.root).as_posix()}")
    else:
        sys.stdout.write(sim_files.render_matrix(paths))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="nrea", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="schema + cross-reference checks on evidence/findings")
    v.add_argument("--no-artifacts", action="store_true", help="skip local artifact hash checks")
    v.set_defaults(func=_cmd_validate)

    g = sub.add_parser("guard", help="block secrets/binaries/bulk code from the public repo")
    g.add_argument("--all", action="store_true", help="check every tracked file")
    g.add_argument("files", nargs="*", help="explicit files (default: staged files)")
    g.set_defaults(func=_cmd_guard)

    s = sub.add_parser("status", help="one-screen progress summary")
    s.set_defaults(func=_cmd_status)

    e = sub.add_parser("evidence", help="evidence registry operations")
    esub = e.add_subparsers(dest="evidence_cmd", required=True)
    ea = esub.add_parser("add", help="append an entry with the next free EV id")
    ea.add_argument("--kind", required=True)
    ea.add_argument("--title", required=True)
    ea.add_argument("--source", required=True)
    ea.add_argument("--summary", required=True)
    ea.add_argument("--platform")
    ea.add_argument("--app-version")
    ea.add_argument("--artifact", help="path under workspace/ (sha256 recorded if it exists)")
    ea.add_argument("--excerpt-file", help="file holding a short sanitized excerpt")
    ea.add_argument("--by", help="who collected it (agent name or 'eli')")
    ea.set_defaults(func=_cmd_evidence_add)
    em = esub.add_parser("amend", help="replace the summary, title or artifact of one entry")
    em.add_argument("id", help="the entry, e.g. EV-0009")
    em.add_argument("--summary-file", help="file holding the whole amended summary")
    em.add_argument("--title")
    em.add_argument("--artifact", help="path under workspace/ (sha256 recorded if it exists)")
    em.set_defaults(func=_cmd_evidence_amend)
    er = esub.add_parser("rotate", help="move the open file's oldest entries into closed parts")
    er.add_argument("--limit", type=int, help="bytes the open file may keep (default: 256 KiB)")
    er.set_defaults(func=_cmd_evidence_rotate)

    h = sub.add_parser("sanitize-har", help="redact secrets/identifiers from a HAR")
    h.add_argument("src")
    h.add_argument("dst")
    h.add_argument(
        "--literal",
        action="append",
        help="exact value to replace everywhere (user id, username); repeatable",
    )
    h.set_defaults(func=_cmd_sanitize)

    n = sub.add_parser("notif-log", help="parse dumpsys notification dumps to JSONL")
    n.add_argument("dumps", nargs="+")
    n.add_argument("--package", default="com.duolingo")
    n.add_argument("--out")
    n.set_defaults(func=_cmd_notiflog)

    c = sub.add_parser("clock-next", help="the next stop of an offline clock run, from a dump")
    c.add_argument("dump", help="a dump folder of scripts/clock-run.sh (alarm.txt, work.txt)")
    c.set_defaults(func=_cmd_clock_next)
    cb = sub.add_parser("clock-brief", help="one dump of a clock run in five lines")
    cb.add_argument("dump", help="a dump folder of scripts/clock-run.sh")
    cb.set_defaults(func=_cmd_clock_brief)

    sf = sub.add_parser("saved-fields", help="single fields of pulled app files, ids masked")
    sf.add_argument("folder", help="a private folder of files pulled by scripts/saved-fields.sh")
    sf.add_argument("--all", action="store_true", help="every field, not only those of interest")
    sf.set_defaults(func=_cmd_saved_fields)

    ps = sub.add_parser(
        "push-script", help="the device script for one push payload of ours (offline only)"
    )
    ps.add_argument("file", help="one payload (a map), or a spec list with --type")
    ps.add_argument("--type", help="the kind to take from a spec list")
    ps.add_argument("--variant", type=int, help="apply the spec entry's n-th variant (from 1)")
    ps.add_argument("--sender", required=True, help="the app's Firebase sender id")
    ps.add_argument("--message-id", required=True)
    ps.add_argument("--sent-ms", required=True, type=int, help="the device's clock, in ms")
    ps.add_argument("--priority", default="normal", choices=["normal", "high"])
    ps.add_argument("--uid-file", help="a file under workspace/ holding the install's user id")
    ps.set_defaults(func=_cmd_push_script)
    pk = sub.add_parser("push-kinds", help="the kinds of a spec list, with their variant counts")
    pk.add_argument("file")
    pk.set_defaults(func=_cmd_push_kinds)

    m = sub.add_parser("sim", help="replay the reconstructed rules over a synthetic user")
    msub = m.add_subparsers(dest="sim_cmd", required=True)
    ml = msub.add_parser("list", help="list the scenarios in findings/sim/scenarios")
    ml.set_defaults(func=_cmd_sim_list)
    mr = msub.add_parser("run", help="print the day-by-day transcript of a scenario")
    mr.add_argument("scenario", nargs="?", help="scenario id (see `nrea sim list`)")
    mr.add_argument("--all", action="store_true", help="every scenario")
    mr.add_argument(
        "--write",
        action="store_true",
        help="write to findings/longitudinal/transcripts/ instead of printing",
    )
    mr.set_defaults(func=_cmd_sim_run)
    mc = msub.add_parser(
        "lifecycle", help="print the lifecycle flow model generated from the rules"
    )
    mc.add_argument("--write", action="store_true", help="write findings/flows/lifecycle.md")
    mc.set_defaults(func=_cmd_sim_lifecycle)
    mm = msub.add_parser(
        "matrix", help="replay the timelines of findings/sim/matrix.yaml for every combination"
    )
    mm.add_argument("--write", action="store_true", help="write findings/longitudinal/matrix.md")
    mm.set_defaults(func=_cmd_sim_matrix)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
