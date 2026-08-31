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
    "docs/lsp-health.md",
    "docs/sources.md",
    "schemas/run.schema.json",
    "schemas/task.schema.json",
    "schemas/manifest.schema.json",
    "schemas/lsp-health.schema.json",
    "scripts/lsp_health_probe.py",
    "data/claims.json",
    "data/lsp-pilot-summary.csv",
    "data/graph-studies-summary.csv",
    "fixtures/go-navigation/go.mod",
    "experiments/lsp/tasks/tasks.jsonl",
    "experiments/lsp/tasks/oracle.jsonl",
    "experiments/graph/tasks/tasks.jsonl",
    "experiments/graph/tasks/oracle.jsonl",
    "tests/fixtures/fake_lsp_server.py",
    "tests/test_lsp_health_probe.py",
)

# Keep these sets in sync with ``write_public_manifest.py``.  Cache directories
# are excluded at any depth; runtime output roots are excluded only at the
# repository root so a reviewed ``docs/raw`` file cannot evade the manifest.
MANIFEST_EXCLUDED_ANY_LEVEL = {
    ".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"
}
MANIFEST_EXCLUDED_ROOT_DIRS = {".venv", "venv", "artifacts", "runs", "raw", "logs"}
MANIFEST_NAME = "PUBLIC-MANIFEST.sha256"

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


def check_task_jsonl(path: Path) -> set[str]:
    """Require the public task contract and return its unique task IDs."""
    task_ids: set[str] = set()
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
            task_id = value["task_id"]
            if not isinstance(task_id, str) or not task_id:
                raise ValueError(f"{path}:{line_no}: task_id must be a non-empty string")
            for field in ("stratum", "mode", "prompt", "success_contract"):
                field_value = value[field]
                if not isinstance(field_value, str) or not field_value.strip():
                    raise ValueError(f"{path}:{line_no}: {field} must be a non-empty string")
            if value["mode"] not in {"read", "write"}:
                raise ValueError(f"{path}:{line_no}: mode must be read or write")
            if task_id in task_ids:
                raise ValueError(f"{path}:{line_no}: duplicate task_id: {task_id}")
            task_ids.add(task_id)
    if not task_ids:
        raise ValueError(f"{path}: JSONL is empty")
    return task_ids


def check_oracle_jsonl(path: Path) -> set[str]:
    """Require one unique task_id per oracle row for task/oracle joins."""
    task_ids: set[str] = set()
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
            task_id = value.get("task_id")
            if not isinstance(task_id, str) or not task_id:
                raise ValueError(f"{path}:{line_no}: task_id must be a non-empty string")
            if task_id in task_ids:
                raise ValueError(f"{path}:{line_no}: duplicate task_id: {task_id}")
            task_ids.add(task_id)
    if not task_ids:
        raise ValueError(f"{path}: JSONL is empty")
    return task_ids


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
        if ".git" in path.parts or path.is_symlink():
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
            try:
                candidate.relative_to(root)
            except ValueError:
                findings.append(
                    f"unsafe local Markdown link outside repository: "
                    f"{path.relative_to(root)} -> {target}"
                )
                continue
            if not candidate.exists():
                findings.append(f"broken local Markdown link: {path.relative_to(root)} -> {target}")
    return findings


def iter_manifest_files(root: Path):
    """Yield the exact regular-file set covered by the release manifest."""
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(root)
        if (any(part in MANIFEST_EXCLUDED_ANY_LEVEL for part in relative.parts)
                or (relative.parts and relative.parts[0] in MANIFEST_EXCLUDED_ROOT_DIRS)):
            continue
        if relative.as_posix() == MANIFEST_NAME:
            continue
        yield relative.as_posix(), path


def check_public_manifest(root: Path) -> list[str]:
    """Verify the reviewed-file hash manifest without following symlinks.

    The manifest is an exact release snapshot, rather than a hand-picked list:
    an unlisted regular file would otherwise bypass the privacy review.
    """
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
    expected = {relative for relative, _ in iter_manifest_files(root)}
    missing = sorted(expected - seen)
    extra = sorted(seen - expected)
    findings.extend(f"PUBLIC-MANIFEST.sha256: unlisted regular file {relative}" for relative in missing)
    findings.extend(f"PUBLIC-MANIFEST.sha256: listed file is outside release set {relative}" for relative in extra)
    if MANIFEST_NAME in seen:
        findings.append(f"{MANIFEST_NAME} must not hash itself")
    return findings


def check_text_privacy(root: Path) -> list[str]:
    findings: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or ".git" in path.parts:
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


def check_symlinks(root: Path) -> list[str]:
    """Reject symlinks so a public checkout cannot hide an external target."""
    return [
        f"symlink is not allowed in public bundle: {path.relative_to(root)}"
        for path in sorted(root.rglob("*"))
        if path.is_symlink() and ".git" not in path.parts
    ]


def check_fixture(root: Path) -> None:
    fixture = root / "fixtures" / "go-navigation"
    if fixture.is_symlink() or not fixture.is_dir():
        raise ValueError("public Go fixture directory must be a real directory")
    fixture_resolved = fixture.resolve()
    try:
        fixture_resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError("public Go fixture resolves outside repository") from exc
    go_mod = fixture / "go.mod"
    if go_mod.is_symlink() or not go_mod.is_file():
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
        schema_names = tuple(sorted(
            path.name for path in (root / "schemas").glob("*.schema.json")
        ))
        json_files = [f"schemas/{name}" for name in schema_names] + ["data/claims.json"]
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
        for task_relative, oracle_relative in (
            ("experiments/lsp/tasks/tasks.jsonl", "experiments/lsp/tasks/oracle.jsonl"),
            ("experiments/graph/tasks/tasks.jsonl", "experiments/graph/tasks/oracle.jsonl"),
        ):
            try:
                task_ids = check_task_jsonl(root / task_relative)
                oracle_ids = check_oracle_jsonl(root / oracle_relative)
                if task_ids != oracle_ids:
                    missing = ", ".join(sorted(task_ids - oracle_ids)) or "(none)"
                    extra = ", ".join(sorted(oracle_ids - task_ids)) or "(none)"
                    raise ValueError(
                        f"{task_relative}: task/oracle IDs differ; missing oracle: {missing}; "
                        f"extra oracle: {extra}"
                    )
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        for relative in ("data/lsp-pilot-summary.csv", "data/graph-studies-summary.csv"):
            try:
                check_csv(root / relative)
            except (OSError, ValueError) as exc:
                failures.append(str(exc))
        symlink_failures = check_symlinks(root)
        failures.extend(symlink_failures)
        failures.extend(check_text_privacy(root))
        failures.extend(check_markdown_links(root))
        failures.extend(check_public_manifest(root))
        if not symlink_failures:
            try:
                check_fixture(root)
            except ValueError as exc:
                failures.append(str(exc))
        else:
            failures.append("skipped Go fixture execution because symlinks are present")
    if failures:
        print("PUBLIC BUNDLE: FAIL")
        for finding in failures:
            print(f"- {finding}")
        return 1
    print("PUBLIC BUNDLE: PASS (offline syntax, task contracts, links, privacy patterns, and Go fixture)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
