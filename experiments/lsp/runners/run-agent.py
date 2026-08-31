#!/usr/bin/env python3
"""Safely prepare or execute one explicit Agent task against the public fixture.

Definition:
    Compose the common prompt and condition-specific guidance, hash the exact
    bytes, and (only with --execute) invoke a user-supplied Agent command without
    shell=True. This is a runner skeleton, not a provider-specific CLI.

Parameters:
    --condition A|B|C|D, --task-id ID, --task-file PATH, --output-dir PATH,
    --working-directory PATH, --agent-cmd COMMAND (required with --execute),
    --execute, --timeout SECONDS.

Outputs and exit codes:
    Dry-run prints the plan. Execute writes prompt.txt, prompt.sha256, stdout.txt,
    stderr.txt and manifest.json. Exit 0 on a completed process, 124 on timeout,
    1 on invalid input or Agent failure.

Examples:
    python3 experiments/lsp/runners/run-agent.py --condition A --task-id LSP-001 \
      --task-file experiments/lsp/tasks/tasks.jsonl --output-dir artifacts/demo
    python3 experiments/lsp/runners/run-agent.py --condition D --task-id LSP-001 \
      --task-file experiments/lsp/tasks/tasks.jsonl --output-dir artifacts/demo \
      --agent-cmd 'my-agent --stdin' --execute
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import shlex
import subprocess
import sys
import time
from pathlib import Path


CONDITIONS = {"A", "B", "C", "D"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare or execute one explicit, non-shell Agent run.",
        epilog=(
            "Outputs: prompt hash, process logs and manifest when --execute. "
            "Examples are in the module docstring. Dry-run is the default."
        ),
    )
    parser.add_argument("--condition", required=True, choices=sorted(CONDITIONS))
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--task-file", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument(
        "--working-directory",
        type=Path,
        help="Agent cwd; relative paths resolve from the repository root "
             "(default: fixtures/go-navigation)",
    )
    parser.add_argument("--agent-cmd", help="explicit command; parsed with shlex, never a shell")
    parser.add_argument("--execute", action="store_true", help="actually invoke the command")
    parser.add_argument("--timeout", type=float, default=1800.0)
    return parser.parse_args()


def load_task(path: Path, task_id: str) -> dict:
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            task = json.loads(line)
            if task.get("task_id") == task_id:
                return task
    raise ValueError(f"task not found: {task_id}")


def compose_prompt(root: Path, condition: str, task: dict) -> bytes:
    base = (root / "experiments/lsp/prompts/base.md").read_text(encoding="utf-8")
    guidance = ""
    if condition in {"B", "D"}:
        guidance += (root / "experiments/lsp/prompts/navigation-guidance.md").read_text(encoding="utf-8")
    # Capability is assigned by the Agent environment/configuration, not by a
    # condition-specific instruction. Keeping LSP guidance out of C/D preserves
    # the protocol's capability × navigation-guidance factorial. The optional
    # lsp-guidance.md file is reserved for a separately labelled exploratory arm.
    text = base + "\n" + guidance + "\n\nTASK:\n" + str(task["prompt"]) + "\n"
    return text.encode("utf-8")


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[3]
    try:
        task_file = args.task_file
        if not task_file.is_absolute():
            task_file = repo_root / task_file
        task = load_task(task_file, args.task_id)
        prompt = compose_prompt(repo_root, args.condition, task)
        command = shlex.split(args.agent_cmd) if args.agent_cmd else []
        if args.execute and not command:
            raise ValueError("--agent-cmd is required with --execute")
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("--timeout must be a finite positive number")
        working_directory = args.working_directory or (repo_root / "fixtures/go-navigation")
        if not working_directory.is_absolute():
            working_directory = repo_root / working_directory
        working_directory = working_directory.resolve()
        if not working_directory.is_dir():
            raise ValueError(f"working directory is not a directory: {working_directory}")
        output_dir = args.output_dir
        if not output_dir.is_absolute():
            output_dir = repo_root / output_dir
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    digest = hashlib.sha256(prompt).hexdigest()
    print(json.dumps({
        "condition": args.condition,
        "task_id": args.task_id,
        "prompt_bytes": len(prompt),
        "prompt_sha256": digest,
        "execute": args.execute,
    }, ensure_ascii=False, indent=2))
    if not args.execute:
        return 0

    output_dir.mkdir(parents=True, exist_ok=True)
    started = dt.datetime.now(dt.timezone.utc)
    monotonic = time.monotonic()
    (output_dir / "prompt.txt").write_bytes(prompt)
    (output_dir / "prompt.sha256").write_text(digest + "\n", encoding="ascii")
    try:
        proc = subprocess.run(
            command,
            input=prompt,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=args.timeout,
            cwd=working_directory,
            check=False,
        )
        status = "completed" if proc.returncode == 0 else "provider_error"
        exit_code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        proc = None
        status = "timeout"
        exit_code = 124
        stdout = exc.stdout or b""
        stderr = exc.stderr or b""
    except OSError as exc:
        proc = None
        status = "harness_invalid"
        exit_code = 127
        stdout = b""
        stderr = f"could not start Agent command: {exc}\n".encode("utf-8")
    else:
        stdout = proc.stdout or b""
        stderr = proc.stderr or b""
    (output_dir / "stdout.txt").write_bytes(stdout)
    (output_dir / "stderr.txt").write_bytes(stderr)
    ended = dt.datetime.now(dt.timezone.utc)
    manifest = {
        "schema_version": "1.0",
        "study_id": "public-fixture-lsp",
        "task_id": args.task_id,
        "condition": args.condition,
        "repeat": 1,
        "status": status,
        "started_at": started.isoformat(),
        "ended_at": ended.isoformat(),
        "exit_code": exit_code,
        "prompt_sha256": digest,
        "agent": command[0],
        "assigned_lsp": args.condition in {"C", "D"},
        "assigned_guidance": args.condition in {"B", "D"},
        "wall_seconds": round(time.monotonic() - monotonic, 6),
        "adoption_attempted": None,
        "backend_valid": None,
        "fallback": None,
        "server_starting": None,
        "no_server": None,
        "empty_result": None,
        "artifacts": ["prompt.txt", "prompt.sha256", "stdout.txt", "stderr.txt"],
        "notes": "Telemetry fields are intentionally null; parse events after the run. "
                  "assigned_lsp is intent only: the caller must configure A/B off and C/D on "
                  "and record server/config hashes. The runner does not provide filesystem, "
                  "network, oracle, or secret isolation.",
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {output_dir / 'manifest.json'}")
    return 0 if status == "completed" else (124 if status == "timeout" else 1)


if __name__ == "__main__":
    sys.exit(main())
