#!/usr/bin/env python3
"""Validate one public evaluation run manifest without touching its data.

Definition:
    Enforce a dependency-free subset of the safety/provenance contract in
    schemas/run.schema.json. It is intentionally not a replacement for a full
    JSON-Schema validator; it does check unknown keys, types, timestamps and
    artifact containment/existence when --root is supplied.

Parameters:
    --manifest PATH  required JSON manifest
    --root PATH      directory against which relative artifact paths are checked

Outputs and exit codes:
    Prints a JSON summary. Exit 0 means valid; exit 1 means invalid input.

Examples:
    python3 scripts/validate_run.py --manifest artifacts/run/manifest.json
    python3 scripts/validate_run.py --manifest ./manifest.json --root ./artifacts/run
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
from pathlib import Path


SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
IDENTIFIER = re.compile(r"^[A-Za-z0-9._-]+$")
STATUSES = {"completed", "task_failure", "timeout", "schema_invalid",
            "provider_error", "treatment_unavailable", "harness_invalid", "superseded"}
ALLOWED_KEYS = {
    "schema_version", "study_id", "task_id", "condition", "repeat", "status",
    "started_at", "ended_at", "exit_code", "prompt_sha256", "fixture_sha256",
    "agent", "model", "effort", "cold_start", "assigned_lsp", "assigned_guidance",
    "wall_seconds", "input_tokens", "output_tokens", "reasoning_tokens",
    "cache_read_tokens", "tool_result_tokens", "adoption_attempted", "backend_valid",
    "backend", "fallback", "server_starting", "no_server", "empty_result",
    "error_class", "quality", "critical_error", "verification", "artifacts", "notes",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a single run manifest and relative artifact paths.",
        epilog=(
            "Outputs: JSON validation summary; exit 0 when valid, 1 otherwise. "
            "Examples: --manifest ./manifest.json; --manifest ./m.json --root ./run"
        ),
    )
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--root", type=Path, help="artifact root for optional file checks")
    return parser.parse_args()


def parse_time(value: object, label: str) -> dt.datetime:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be an ISO date-time string")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{label} is not ISO date-time: {value}") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{label} must include a timezone")
    return parsed


def validate(payload: dict, root: Path | None) -> list[str]:
    errors: list[str] = []
    unknown = sorted(set(payload) - ALLOWED_KEYS)
    if unknown:
        errors.append(f"unknown fields: {', '.join(unknown)}")
    required = ("schema_version", "study_id", "task_id", "condition", "repeat",
                "status", "started_at", "ended_at")
    for key in required:
        if key not in payload:
            errors.append(f"missing {key}")
    if any(key not in payload for key in required):
        return errors
    if payload["schema_version"] != "1.0":
        errors.append("schema_version must be 1.0")
    if (not isinstance(payload["study_id"], str)
            or not IDENTIFIER.fullmatch(payload["study_id"])):
        errors.append("study_id must be a non-empty identifier")
    if (not isinstance(payload["task_id"], str)
            or not IDENTIFIER.fullmatch(payload["task_id"])):
        errors.append("task_id must be a non-empty identifier")
    if (not isinstance(payload["condition"], str)
            or payload["condition"] not in {"A", "B", "C", "D", "baseline", "treatment"}):
        errors.append("invalid condition")
    if (isinstance(payload["repeat"], bool)
            or not isinstance(payload["repeat"], int) or payload["repeat"] < 1):
        errors.append("repeat must be a positive integer")
    if (not isinstance(payload["status"], str)
            or payload["status"] not in STATUSES):
        errors.append("invalid status")
    try:
        started = parse_time(payload["started_at"], "started_at")
        ended = parse_time(payload["ended_at"], "ended_at")
        if ended < started:
            errors.append("ended_at precedes started_at")
    except ValueError as exc:
        errors.append(str(exc))
    for key in ("prompt_sha256", "fixture_sha256"):
        value = payload.get(key)
        if value is not None and (not isinstance(value, str) or not SHA256.fullmatch(value)):
            errors.append(f"{key} must be null or a 64-character SHA-256")
    if "exit_code" in payload and payload["exit_code"] is not None and (
            isinstance(payload["exit_code"], bool) or not isinstance(payload["exit_code"], int)):
        errors.append("exit_code must be an integer or null")
    for key in ("wall_seconds", "quality"):
        value = payload.get(key)
        if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0):
            errors.append(f"{key} must be null or non-negative")
    for key in ("input_tokens", "output_tokens", "reasoning_tokens",
                "cache_read_tokens", "tool_result_tokens"):
        value = payload.get(key)
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
            errors.append(f"{key} must be null or a non-negative integer")
    for key in ("assigned_lsp", "assigned_guidance", "cold_start"):
        if key in payload and payload[key] is not None and not isinstance(payload[key], bool):
            errors.append(f"{key} must be boolean or null")
    for key in ("adoption_attempted", "fallback", "server_starting", "no_server", "empty_result"):
        if key in payload and payload[key] is not None and not isinstance(payload[key], bool):
            errors.append(f"{key} must be boolean or null")
    if payload["status"] == "completed":
        if payload.get("wall_seconds") is None:
            errors.append("completed run needs wall_seconds")
        if payload.get("exit_code") not in (None, 0):
            errors.append("completed run must have exit_code 0 or null")
    if root is not None:
        root = root.resolve()
        artifacts = payload.get("artifacts", [])
        if artifacts and not isinstance(artifacts, list):
            errors.append("artifacts must be a list when present")
        for item in artifacts if isinstance(artifacts, list) else []:
            if not isinstance(item, str) or item.startswith("/") or ".." in Path(item).parts:
                errors.append(f"artifact path is not relative and safe: {item!r}")
            else:
                candidate = (root / item).resolve()
                if not candidate.is_relative_to(root):
                    errors.append(f"artifact path escapes root: {item!r}")
                elif (root / item).is_symlink():
                    errors.append(f"artifact path must not be a symlink: {item!r}")
                elif not candidate.is_file():
                    errors.append(f"artifact file is missing: {item!r}")
    return errors


def main() -> int:
    args = parse_args()
    try:
        payload = json.loads(args.manifest.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("manifest must be a JSON object")
        errors = validate(payload, args.root)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        errors = [str(exc)]
    result = {"valid": not errors, "manifest": args.manifest.name, "errors": errors}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
