#!/usr/bin/env python3
"""Validate the public, offline portion of the evaluation bundle.

Definition:
    Check required files, JSON/JSONL/CSV syntax, task contracts, local Markdown
    links, privacy patterns, and the public fixture without invoking an Agent or
    accessing a network.

Parameters:
    --root PATH  repository root (default: the parent of this script)

Outputs and exit codes:
    Prints a deterministic pass/fail summary. Exit 0 means all checks pass;
    exit 1 means a release hygiene or data check failed.

Examples:
    python3 scripts/validate_public_bundle.py
    python3 scripts/validate_public_bundle.py --root /path/to/checkout
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


REQUIRED = (
    "README.md",
    "LICENSE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CITATION.cff",
    "PUBLIC-MANIFEST.sha256",
    "docs/findings.md",
    "docs/results.md",
    "docs/methodology.md",
    "docs/limitations-and-errata.md",
    "docs/gpt-pro-research-prompt.md",
    "docs/deepresearch.md",
    "docs/sources.md",
    "schemas/run.schema.json",
    "schemas/task.schema.json",
    "schemas/manifest.schema.json",
    "data/claims.json",
    "data/lsp-pilot-summary.csv",
    "data/graph-studies-summary.csv",
    "fixtures/go-navigation/go.mod",
    "experiments/lsp/tasks/tasks.jsonl",
    "experiments/lsp/tasks/oracle.jsonl",
    "experiments/graph/tasks/tasks.jsonl",
    "experiments/graph/tasks/oracle.jsonl",
)

SCHEMA_NAMES = tuple(
    sorted(path.name for path in (Path(__file__).resolve().parents[1] / "schemas").glob("*.schema.json"))
)

FORBIDDEN = (
    re.compile(r"(?i)(?:^|[^a-z])(?:ghp|github_pat)_[A-Za-z0-9_-]+"),
    re.compile(r"(?i)BEGIN (?:RSA|OPENSSH|EC|DSA) PRIVATE KEY"),
    re.compile(r"(?i)Bearer\s+[A-Za-z0-9._-]{20,}"),
    re.compile(r"(?:^|[\s(])/(?:root|home|Users|data/code)(?:[/\s)]|$)"),
    re.compile(r"(?i)\b[A-Za-z0-9._%+-]+@tencent\.com\b"),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate the public bundle without network or LLM calls.",
        epilog=(
            "Outputs: a check summary; exit 0 on success and 1 on any finding. "
            "Examples: python3 scripts/validate_public_bundle.py; "
            "python3 scripts/validate_public_bundle.py --root ./"
        ),
    )
    parser.add_argument("--root", type=Path, help="repository root")
    return parser.parse_args()


def read_json(path: Path) -> object:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def check_jsonl(path: Path) -> int:
    count = 0
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_no}: expected an object")
            count += 1
    if count == 0:
        raise ValueError(f"{path}: JSONL is empty")
    return count


def check_task_jsonl(path: Path) -> int:
    """Require the public task contract, including its success criterion."""
    count = 0
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_no}: expected an object")
            required = {"task_id", "stratum", "mode", "prompt", "success_contract"}
            missing = sorted(required - value.keys())
            if missing:
                raise ValueError(f"{path}:{line_no}: missing task fields: {', '.join(missing)}")
            count += 1
    if count == 0:
        raise ValueError(f"{path}: JSONL is empty")
    return count


def check_csv(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"{path}: missing CSV header")
        rows = list(reader)
    if not rows:
        raise ValueError(f"{path}: CSV has no data rows")
    return len(rows)


def check_markdown_links(root: Path) -> list[str]:
    """Check relative Markdown links; external links are intentionally untouched."""
    findings: list[str] = []
    link_pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for path in sorted(root.rglob("*.md")):
        if ".git" in path.parts:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for target in link_pattern.findall(content):
            target = target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            candidate = (path.parent / target).resolve()
            if not candidate.exists():
                findings.append(f"broken local Markdown link: {path.relative_to(root)} -> {target}")
    return findings


def check_public_manifest(root: Path) -> list[str]:
    """Verify the reviewed-file hash manifest without following symlinks."""
    manifest = root / "PUBLIC-MANIFEST.sha256"
    findings: list[str] = []
    seen: set[str] = set()
    try:
        lines = manifest.read_text(encoding="ascii").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        return [f"PUBLIC-MANIFEST.sha256: {exc}"]
    for line_no, line in enumerate(lines, 1):
        parts = line.split("  ", 1)
        if len(parts) != 2 or not re.fullmatch(r"[0-9a-f]{64}", parts[0]):
            findings.append(f"PUBLIC-MANIFEST.sha256:{line_no}: malformed line")
            continue
        digest, relative = parts
        if relative in seen:
            findings.append(f"PUBLIC-MANIFEST.sha256:{line_no}: duplicate path {relative}")
            continue
        seen.add(relative)
        path = root / relative
        if (not relative or Path(relative).is_absolute()
                or ".." in Path(relative).parts or not path.is_file()
                or path.is_symlink()):
            findings.append(f"PUBLIC-MANIFEST.sha256:{line_no}: unsafe or missing path {relative}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            findings.append(f"PUBLIC-MANIFEST.sha256:{line_no}: hash mismatch {relative}")
    if "PUBLIC-MANIFEST.sha256" in seen:
        findings.append("PUBLIC-MANIFEST.sha256 must not hash itself")
    return findings


def check_text_privacy(root: Path) -> list[str]:
    findings: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern in FORBIDDEN:
            if pattern.search(text):
                findings.append(f"possible sensitive pattern in {path.relative_to(root)}")
                break
    return findings


def check_fixture(root: Path) -> None:
    fixture = root / "fixtures" / "go-navigation"
    if not (fixture / "go.mod").is_file():
        raise ValueError("public Go fixture is missing go.mod")
    try:
        proc = subprocess.run(
            ["go", "test", "./..."],
            cwd=fixture,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except FileNotFoundError as exc:
        raise ValueError("go is required to validate the public fixture") from exc
    if proc.returncode != 0:
        raise ValueError(f"go test failed:\n{proc.stdout}\n{proc.stderr}")


def main() -> int:
    args = parse_args()
    root = (args.root or Path(__file__).resolve().parents[1]).resolve()
    failures: list[str] = []
    for relative in REQUIRED:
        if not (root / relative).is_file():
            failures.append(f"missing required file: {relative}")
    if not failures:
        json_files = [f"schemas/{name}" for name in SCHEMA_NAMES] + ["data/claims.json"]
        for relative in json_files:
            try:
                read_json(root / relative)
            except (OSError, json.JSONDecodeError, ValueError) as exc:
                failures.append(f"{relative}: {exc}")
        for relative in ("experiments/lsp/tasks/tasks.jsonl",
                         "experiments/lsp/tasks/oracle.jsonl",
                         "experiments/graph/tasks/oracle.jsonl"):
            try:
                check_jsonl(root / relative)
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        for relative in ("experiments/lsp/tasks/tasks.jsonl",
                         "experiments/graph/tasks/tasks.jsonl"):
            try:
                check_task_jsonl(root / relative)
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        for relative in ("data/lsp-pilot-summary.csv", "data/graph-studies-summary.csv"):
            try:
                check_csv(root / relative)
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        failures.extend(check_text_privacy(root))
        failures.extend(check_markdown_links(root))
        failures.extend(check_public_manifest(root))
        try:
            check_fixture(root)
        except ValueError as exc:
            failures.append(str(exc))
    if failures:
        print("PUBLIC BUNDLE: FAIL")
        for finding in failures:
            print(f"- {finding}")
        return 1
    print("PUBLIC BUNDLE: PASS (offline syntax, task contracts, links, privacy patterns, and Go fixture)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
