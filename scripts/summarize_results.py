#!/usr/bin/env python3
"""Create a deterministic, condition-level summary from run CSV rows.

Definition:
    Aggregate completed and failed runs without deleting failures. Numeric columns
    are summarized as count, sum and median; missing values remain missing.

Parameters:
    --input PATH   CSV containing at least study_id, condition and status
    --output PATH  destination CSV (default: stdout)

Outputs and exit codes:
    A CSV with one row per study/condition/metric. Exit 0 on success, 1 on bad input.

Examples:
    python3 scripts/summarize_results.py --input runs.csv --output summary.csv
    python3 scripts/summarize_results.py --input runs.csv
"""

from __future__ import annotations

import argparse
import csv
import io
from decimal import Decimal, InvalidOperation, localcontext
import statistics
import sys
from collections import defaultdict
from pathlib import Path


NUMERIC = ("wall_seconds", "input_tokens", "output_tokens", "reasoning_tokens",
           "cache_read_tokens", "tool_result_tokens", "quality")
INTEGER_METRICS = {"input_tokens", "output_tokens", "reasoning_tokens",
                   "cache_read_tokens", "tool_result_tokens"}
STATUSES = {
    "completed", "task_failure", "timeout", "schema_invalid", "provider_error",
    "treatment_unavailable", "harness_invalid", "superseded",
}


def format_decimal(value: Decimal) -> str:
    """Render a Decimal without scientific notation or needless zeroes."""
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggregate run CSV rows while retaining failure counts.",
        epilog=(
            "Outputs: CSV rows with n, completed_n, failed_n, sum and median. "
            "Examples: --input runs.csv --output summary.csv; --input runs.csv"
        ),
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def make_summary(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    required = {"study_id", "condition", "status"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"CSV must include columns: {', '.join(sorted(required))}")
    groups: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row_no, row in enumerate(rows, 2):
        for key in required:
            value = row.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"row {row_no} has missing {key}")
        if row["status"].strip() not in STATUSES:
            raise ValueError(f"row {row_no} has invalid status: {row['status']!r}")
        groups[(row["study_id"].strip(), row["condition"].strip())].append(row)
    output: list[dict[str, str]] = []
    for (study_id, condition), group in sorted(groups.items()):
        completed = sum(row.get("status") == "completed" for row in group)
        failed = len(group) - completed
        for metric in NUMERIC:
            values: list[Decimal] = []
            for row in group:
                raw_value = row.get(metric, "")
                if raw_value is None:
                    raw = ""
                elif isinstance(raw_value, str):
                    raw = raw_value.strip()
                else:
                    raise ValueError(f"{metric} must be text or empty: {raw_value!r}")
                if raw in {"", "null", "unknown", "NA"}:
                    continue
                try:
                    value = Decimal(raw)
                    if (not value.is_finite() or value < 0
                            or (metric in INTEGER_METRICS
                                and value != value.to_integral_value())):
                        raise ValueError
                    values.append(value)
                except (InvalidOperation, ValueError) as exc:
                    raise ValueError(f"{metric} is not numeric: {raw!r}") from exc
            # A local high-precision context keeps large provider counters exact
            # while retaining Decimal-based arithmetic instead of binary floats.
            with localcontext() as context:
                context.prec = max(
                    [100, *(max(1, len(value.as_tuple().digits)) for value in values)]
                )
                total = sum(values, Decimal(0)) if values else None
                median = statistics.median(values) if values else None
            output.append({
                "study_id": study_id,
                "condition": condition,
                "metric": metric,
                "n": str(len(group)),
                "completed_n": str(completed),
                "failed_n": str(failed),
                "observed_n": str(len(values)),
                "sum": "" if total is None else format_decimal(total),
                "median": "" if median is None else format_decimal(median),
            })
    return output


def main() -> int:
    args = parse_args()
    try:
        with args.input.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        summary = make_summary(rows)
        fields = ["study_id", "condition", "metric", "n", "completed_n", "failed_n",
                  "observed_n", "sum", "median"]
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(buffer.getvalue(), encoding="utf-8")
            print(f"wrote {args.output.name}")
        else:
            sys.stdout.write(buffer.getvalue())
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
