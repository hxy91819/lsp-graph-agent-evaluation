import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import validate_public_bundle as public_bundle


ROOT = Path(__file__).resolve().parents[1]


class PublicBundleTests(unittest.TestCase):
    def test_public_bundle_validator(self):
        proc = subprocess.run(
            [sys.executable, "scripts/validate_public_bundle.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    @unittest.skipUnless(os.name == "posix", "symlink safety test requires POSIX")
    def test_manifest_writer_rejects_output_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            keep = root / "keep.txt"
            keep.write_text("must remain\n", encoding="utf-8")
            link = root / "PUBLIC-MANIFEST.sha256"
            try:
                link.symlink_to(keep)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks are unavailable on this platform")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/write_public_manifest.py"),
                 "--root", str(root), "--output", str(link)],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("symlink", proc.stderr)
            self.assertEqual(keep.read_text(encoding="utf-8"), "must remain\n")

    @unittest.skipUnless(os.name == "posix", "symlink safety test requires POSIX")
    def test_fixture_symlink_is_rejected_before_go_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / "outside"
            outside.mkdir()
            (outside / "go.mod").write_text("module outside\n", encoding="utf-8")
            fixtures = root / "fixtures"
            fixtures.mkdir()
            (fixtures / "go-navigation").symlink_to(outside, target_is_directory=True)
            with mock.patch.object(public_bundle.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    public_bundle.check_fixture(root)
            run.assert_not_called()

    def test_run_validator_accepts_completed_manifest(self):
        manifest = {
            "schema_version": "1.0",
            "study_id": "test-study",
            "task_id": "LSP-001",
            "condition": "A",
            "repeat": 1,
            "status": "completed",
            "started_at": "2026-08-31T00:00:00+00:00",
            "ended_at": "2026-08-31T00:00:01+00:00",
            "wall_seconds": 1,
            "adoption_attempted": False,
            "fallback": False,
            "server_starting": False,
            "no_server": False,
            "empty_result": False,
            "artifacts": ["stdout.txt"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "stdout.txt").write_text("ok\n", encoding="utf-8")
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/validate_run.py"),
                 "--manifest", str(path), "--root", str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn('"valid": true', proc.stdout)

    def test_summary_retains_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "runs.csv"
            source.write_text(
                "study_id,condition,status,wall_seconds,quality\n"
                "s,A,completed,2,1\n"
                "s,A,timeout,9,\n",
                encoding="utf-8",
            )
            output = root / "summary.csv"
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/summarize_results.py"),
                 "--input", str(source), "--output", str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            with output.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        wall = next(row for row in rows if row["metric"] == "wall_seconds")
        self.assertEqual(wall["n"], "2")
        self.assertEqual(wall["failed_n"], "1")
        self.assertEqual(wall["observed_n"], "2")

    def test_summary_keeps_large_token_integers_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "runs.csv"
            source.write_text(
                "study_id,condition,status,input_tokens\n"
                "s,A,completed,97212470\n"
                "s,A,completed,1\n",
                encoding="utf-8",
            )
            output = root / "summary.csv"
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/summarize_results.py"),
                 "--input", str(source), "--output", str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            with output.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        tokens = next(row for row in rows if row["metric"] == "input_tokens")
        self.assertEqual(tokens["sum"], "97212471")
        self.assertEqual(tokens["median"], "48606235.5")

    def test_run_validator_rejects_unknown_field_and_missing_artifact(self):
        manifest = {
            "schema_version": "1.0",
            "study_id": "test-study",
            "task_id": "LSP-001",
            "condition": "A",
            "repeat": 1,
            "status": "completed",
            "started_at": "2026-08-31T00:00:00+00:00",
            "ended_at": "2026-08-31T00:00:01+00:00",
            "wall_seconds": 1,
            "exit_code": 0,
            "adoption_attempted": None,
            "fallback": None,
            "server_starting": None,
            "no_server": None,
            "empty_result": None,
            "artifacts": ["missing.txt"],
            "unexpected": True,
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/validate_run.py"),
                 "--manifest", str(path), "--root", str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unknown fields", proc.stdout)
        self.assertIn("artifact file is missing", proc.stdout)

    def test_run_validator_handles_unhashable_condition_and_status(self):
        manifest = {
            "schema_version": "1.0",
            "study_id": "test-study",
            "task_id": "LSP-001",
            "condition": [],
            "repeat": 1,
            "status": {},
            "started_at": "2026-08-31T00:00:00+00:00",
            "ended_at": "2026-08-31T00:00:01+00:00",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/validate_run.py"),
                 "--manifest", str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("invalid condition", proc.stdout)
        self.assertIn("invalid status", proc.stdout)

    def test_runner_execute_records_assignment_but_not_fake_telemetry(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            proc = subprocess.run(
                [sys.executable, str(ROOT / "experiments/lsp/runners/run-agent.py"),
                 "--condition", "D", "--task-id", "LSP-001",
                 "--task-file", "experiments/lsp/tasks/tasks.jsonl",
                 "--output-dir", str(output),
                 "--agent-cmd", "python3 -c 'import sys; print(sys.stdin.read())'",
                 "--execute", "--timeout", "30"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(manifest["assigned_lsp"])
        self.assertTrue(manifest["assigned_guidance"])
        self.assertIsNone(manifest["adoption_attempted"])
        self.assertIsNone(manifest["backend_valid"])

    def test_runner_dry_run_does_not_require_empty_output_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "existing"
            output.mkdir()
            (output / "prior.txt").write_text("keep\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "experiments/lsp/runners/run-agent.py"),
                 "--condition", "A", "--task-id", "LSP-001",
                 "--task-file", "experiments/lsp/tasks/tasks.jsonl",
                 "--output-dir", str(output)],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_runner_rejects_stale_output_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            output.mkdir()
            (output / "events.jsonl").write_text("old\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "experiments/lsp/runners/run-agent.py"),
                 "--condition", "A", "--task-id", "LSP-001",
                 "--task-file", "experiments/lsp/tasks/tasks.jsonl",
                 "--output-dir", str(output), "--agent-cmd", "python3 -c 'pass'",
                 "--execute", "--force"],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("non-run files", proc.stderr)

    def test_runner_rejects_output_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "target"
            target.mkdir()
            link = root / "link"
            try:
                link.symlink_to(target, target_is_directory=True)
            except (NotImplementedError, OSError):
                self.skipTest("symlinks are unavailable on this platform")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "experiments/lsp/runners/run-agent.py"),
                 "--condition", "A", "--task-id", "LSP-001",
                 "--task-file", "experiments/lsp/tasks/tasks.jsonl",
                 "--output-dir", str(link), "--agent-cmd", "python3 -c 'pass'",
                 "--execute"],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("symlink", proc.stderr)

    def test_runner_timeout_records_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "timeout"
            proc = subprocess.run(
                [sys.executable, str(ROOT / "experiments/lsp/runners/run-agent.py"),
                 "--condition", "A", "--task-id", "LSP-001",
                 "--task-file", "experiments/lsp/tasks/tasks.jsonl",
                 "--output-dir", str(output), "--agent-cmd",
                 "python3 -c 'import time; time.sleep(2)'", "--execute", "--timeout", "0.1"],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 124, proc.stdout + proc.stderr)
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "timeout")

    def test_runner_manifest_redacts_agent_executable_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            proc = subprocess.run(
                [sys.executable, str(ROOT / "experiments/lsp/runners/run-agent.py"),
                 "--condition", "A", "--task-id", "LSP-001",
                 "--task-file", "experiments/lsp/tasks/tasks.jsonl",
                 "--output-dir", str(output), "--agent-cmd",
                 f"{sys.executable} -c 'print(1)'", "--execute"],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["agent"], Path(sys.executable).name)
        self.assertNotIn(str(Path(sys.executable).parent), manifest["agent"])

    def test_summary_rejects_negative_or_missing_row_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            negative = root / "negative.csv"
            negative.write_text(
                "study_id,condition,status,wall_seconds\n"
                "s,A,completed,-1\n", encoding="utf-8"
            )
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/summarize_results.py"),
                 "--input", str(negative)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("not numeric", proc.stderr)
            missing = root / "missing.csv"
            missing.write_text(
                "study_id,condition,status\n"
                "s,A,completed\n"
                "s,,timeout\n", encoding="utf-8"
            )
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts/summarize_results.py"),
                 "--input", str(missing)],
                capture_output=True, text=True, check=False,
            )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("missing condition", proc.stderr)


if __name__ == "__main__":
    unittest.main()
