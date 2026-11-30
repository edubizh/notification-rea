"""Public-repo content guard.

This repository is public. It must never contain Duolingo's binaries or bulk decompiled code
(copyright), captures with session material, credentials, or personal identifiers. The guard
runs as a git pre-commit hook and in CI. A file can opt out of the *content* checks (never the
path/size checks) with a line containing ``nrea-guard: allow-content``.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ALLOW_PRAGMA = "nrea-guard: allow-content"
MAX_BYTES = 512 * 1024
MAX_FENCED_LINES = 40
SIZE_EXEMPT = frozenset({"uv.lock"})

FORBIDDEN_SUFFIXES = frozenset(
    {
        ".apk",
        ".apks",
        ".xapk",
        ".apkm",
        ".aab",
        ".dex",
        ".odex",
        ".oat",
        ".vdex",
        ".jar",
        ".so",
        ".ipa",
        ".har",
        ".saz",
        ".pcap",
        ".pcapng",
        ".mitm",
        ".flow",
        ".hprof",
        ".keystore",
        ".jks",
        ".p12",
        ".pfx",
        ".pem",
        ".key",
        ".crt",
        ".der",
        ".sqlite",
        ".db",
        ".realm",
        ".smali",
        ".mp4",
        ".mov",
        ".webm",
    }
)
FORBIDDEN_DIR_NAMES = frozenset(
    {
        "workspace",
        "decompiled",
        "jadx",
        "jadx-out",
        "apktool-out",
        "smali",
        "sources",
        "captures",
        "node_modules",
        ".venv",
    }
)
WORKSPACE_ALLOWED = frozenset({"workspace/README.md", "workspace/.gitkeep"})

_CONTENT_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("bearer token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{20,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("FCM registration token", re.compile(r"\b[A-Za-z0-9_-]{20,}:APA91b[A-Za-z0-9_-]{60,}")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("Anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("cookie header", re.compile(r"(?im)^\s*(?:set-)?cookie\s*:\s*\S+=\S{12,}")),
)
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_EMAIL_DOMAIN_ALLOW = re.compile(
    r"(?i)(^|\.)(example\.(com|org|net)|test|invalid|localhost|users\.noreply\.github\.com)$"
)
_EMAIL_LOCAL_ALLOW = re.compile(r"(?i)^(noreply|no-reply|support|help|press|privacy|security)$")


@dataclass(frozen=True)
class Violation:
    path: str
    rule: str
    detail: str

    def __str__(self) -> str:
        return f"{self.path}: [{self.rule}] {self.detail}"


def check_path(rel: str, size: int | None) -> list[Violation]:
    out: list[Violation] = []
    path = PurePosixPath(rel)
    if rel in WORKSPACE_ALLOWED:
        return out
    if path.suffix.lower() in FORBIDDEN_SUFFIXES:
        out.append(Violation(rel, "forbidden-type", f"{path.suffix} files never go in this repo"))
    bad_dirs = [p for p in path.parts[:-1] if p.lower() in FORBIDDEN_DIR_NAMES]
    if bad_dirs:
        out.append(Violation(rel, "forbidden-dir", f"path contains '{bad_dirs[0]}/'"))
    if size is not None and size > MAX_BYTES and rel not in SIZE_EXEMPT:
        out.append(Violation(rel, "too-large", f"{size} bytes > {MAX_BYTES}"))
    return out


def _max_fenced_run(text: str) -> int:
    longest = run = 0
    inside = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            if inside:
                longest = max(longest, run)
            inside, run = not inside, 0
            continue
        if inside:
            run += 1
    return max(longest, run if inside else 0)


def check_content(rel: str, text: str) -> list[Violation]:
    if ALLOW_PRAGMA in text:
        return []
    out: list[Violation] = []
    for rule, pattern in _CONTENT_RULES:
        m = pattern.search(text)
        if m:
            line = text.count("\n", 0, m.start()) + 1
            out.append(Violation(rel, "secret", f"{rule} at line {line}"))
    for m in _EMAIL.finditer(text):
        local, domain = m.group(0).split("@", 1)
        if not (_EMAIL_DOMAIN_ALLOW.search(domain) or _EMAIL_LOCAL_ALLOW.match(local)):
            line = text.count("\n", 0, m.start()) + 1
            out.append(Violation(rel, "personal-data", f"email address at line {line}"))
            break
    is_findings = rel.startswith(("findings/", "evidence/", "docs/"))
    if is_findings and rel.endswith(".md") and _max_fenced_run(text) > MAX_FENCED_LINES:
        out.append(
            Violation(
                rel,
                "bulk-code",
                f"fenced block longer than {MAX_FENCED_LINES} lines; quote a short excerpt and "
                "cite the evidence id instead of pasting decompiled code",
            )
        )
    return out


def check_files(root: Path, rels: list[str]) -> list[Violation]:
    out: list[Violation] = []
    for rel in rels:
        full = root / rel
        if not full.is_file():
            continue  # deleted in this change
        size = full.stat().st_size
        out.extend(check_path(rel, size))
        if size <= MAX_BYTES:
            try:
                text = full.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                if PurePosixPath(rel).suffix.lower() not in {
                    ".png",
                    ".jpg",
                    ".jpeg",
                    ".gif",
                    ".webp",
                    ".svg",
                    ".ico",
                }:
                    out.append(Violation(rel, "binary", "unexpected binary file"))
                continue
            out.extend(check_content(rel, text))
    return out


def _git(root: Path, *args: str) -> list[str]:
    result = subprocess.run(  # noqa: S603 - fixed git argv, no shell
        ["git", *args],  # noqa: S607
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return [line for line in result.stdout.splitlines() if line]


def staged_files(root: Path) -> list[str]:
    return _git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR")


def tracked_files(root: Path) -> list[str]:
    return _git(root, "ls-files")
