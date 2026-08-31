#!/usr/bin/env python3
"""Write a deterministic SHA-256 manifest for the reviewed public tree.

Definition:
    Hash every regular file below a repository root except generated/runtime
    directories (cache names at any depth and runtime roots at the repository
    root) and the manifest itself. The output is suitable for checking
    that a release checkout has not changed after review.

Parameters:
    --root PATH    repository root (default: parent of this script)
    --output PATH  manifest path (default: PUBLIC-MANIFEST.sha256 under root)

Outputs and exit codes:
    Writes one ``sha256  relative/path`` line per included file. Exit 0 on
    success and 1 on invalid paths or I/O errors.

Examples:
    python3 scripts/write_public_manifest.py
    python3 scripts/write_public_manifest.py --output PUBLIC-MANIFEST.sha256
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path


EXCLUDED_ANY_LEVEL = {
    ".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"
}
EXCLUDED_ROOT_DIRS = {".venv", "venv", "artifacts", "runs", "raw", "logs"}
DEFAULT_NAME = "PUBLIC-MANIFEST.sha256"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a deterministic SHA-256 manifest for reviewed files.",
        epilog=(
            "Outputs: sha256sum-style lines; exit 0 on success. "
            "Examples: --root .; --output PUBLIC-MANIFEST.sha256"
        ),
    )
    parser.add_argument("--root", type=Path, help="repository root")
    parser.add_argument("--output", type=Path, help="manifest destination")
    return parser.parse_args()


def iter_files(root: Path, output: Path):
    output_resolved = output.resolve()
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(root)
        if (any(part in EXCLUDED_ANY_LEVEL for part in relative.parts)
                or (relative.parts and relative.parts[0] in EXCLUDED_ROOT_DIRS)):
            continue
        if path.resolve() == output_resolved:
            continue
        yield path


def reject_symlink_components(path: Path) -> None:
    """Reject an output path that could redirect a release write.

    Check the lexical path before resolving it: resolving first would make an
    existing symlink indistinguishable from its target and could overwrite a
    different reviewed file (or a path outside the checkout).
    """
    current = path
    while True:
        if current.is_symlink():
            raise ValueError(f"output path may not contain a symlink: {current}")
        if current.parent == current:
            return
        current = current.parent


def main() -> int:
    args = parse_args()
    root = (args.root or Path(__file__).resolve().parents[1]).resolve()
    output = args.output or (root / DEFAULT_NAME)
    if not output.is_absolute():
        output = root / output
    try:
        if not root.is_dir():
            raise ValueError(f"root is not a directory: {root}")
        reject_symlink_components(output)
        output = output.resolve()
        if not output.parent.resolve().is_relative_to(root):
            raise ValueError("output must be inside root")
        lines: list[str] = []
        for path in iter_files(root, output):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            relative = path.relative_to(root).as_posix()
            lines.append(f"{digest}  {relative}\n")
        output.write_text("".join(lines), encoding="ascii")
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {output.name} ({len(lines)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
