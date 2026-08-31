from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "scripts" / "lsp_health_probe.py"
FAKE_SERVER = ROOT / "tests" / "fixtures" / "fake_lsp_server.py"
FIXTURE = ROOT / "fixtures" / "go-navigation"
PROBE_FILE = "internal/domain/order.go"
# `Save` starts at line 13, column 3 in the public fixture.  The CLI is
# deliberately 1-based; the probe converts it to LSP's 0-based UTF-16 offset.
POSITION = "13:3"


class LspHealthProbeTests(unittest.TestCase):
    def run_probe(self, mode: str, *extra: str, timeout: float = 10.0) -> tuple[int, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "health.json"
            command = [
                sys.executable,
                str(PROBE),
                "--root",
                str(FIXTURE),
                "--file",
                PROBE_FILE,
                "--position",
                POSITION,
                "--check",
                "documentSymbol",
                "--check",
                "definition",
                "--check",
                "references",
                "--check",
                "hover",
                "--check",
                "diagnostics",
                "--startup-timeout",
                "0.5",
                "--request-timeout",
                "0.2",
                "--diagnostics-wait",
                "0.2",
                "--output",
                str(output),
                "--",
                sys.executable,
                str(FAKE_SERVER),
                "--mode",
                mode,
                *extra,
            ]
            proc = subprocess.run(
                command,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
                env={**os.environ, "PYTHONUNBUFFERED": "1"},
            )
            self.assertTrue(output.is_file(), proc.stdout + proc.stderr)
            result = json.loads(output.read_text(encoding="utf-8"))
        return proc.returncode, result

    def test_help_contains_contract_and_two_examples(self):
        proc = subprocess.run(
            [sys.executable, str(PROBE), "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Outputs", proc.stdout)
        self.assertGreaterEqual(proc.stdout.count("python3 scripts/lsp_health_probe.py"), 2)

    def test_healthy_server_passes_and_handles_interleaved_peer_request(self):
        code, result = self.run_probe("healthy")
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(result["lifecycle"]["initialized"])
        self.assertEqual(result["lifecycle"]["shutdown"], "graceful")
        self.assertEqual(result["lifecycle"]["exit_code"], 0)
        self.assertTrue(result["classification"]["backend_valid"])
        self.assertEqual(result["classification"]["fallback"], "not_applicable")
        self.assertEqual(result["messages"]["server_requests"], 1)
        self.assertEqual({check["status"] for check in result["checks"]}, {"ok"})

    def test_empty_options_capabilities_are_advertised(self):
        code, result = self.run_probe("options-capabilities")
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(all(check["capability_advertised"] for check in result["checks"][:4]))

    def test_document_symbols_do_not_require_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "health.json"
            command = [
                sys.executable,
                str(PROBE),
                "--root",
                str(FIXTURE),
                "--file",
                PROBE_FILE,
                "--check",
                "documentSymbol",
                "--output",
                str(output),
                "--",
                sys.executable,
                str(FAKE_SERVER),
                "--mode",
                "healthy",
            ]
            proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(result["status"], "healthy")
        self.assertEqual(result["checks"][0]["status"], "ok")

    def test_empty_result_is_distinct_from_transport_failure(self):
        code, result = self.run_probe("empty")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(all(check["status"] == "empty" for check in result["checks"][:4]))
        self.assertFalse(result["classification"]["request_failed"])
        self.assertFalse(result["classification"]["no_server"])

    def test_empty_hover_content_is_not_healthy(self):
        code, result = self.run_probe("empty-hover")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "partial")
        hover = next(check for check in result["checks"] if check["name"] == "hover")
        self.assertEqual(hover["status"], "empty")
        self.assertEqual(hover["result_count"], 0)

    def test_missing_push_diagnostics_is_partial_not_healthy(self):
        code, result = self.run_probe("no-diagnostics")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["checks"][-1]["status"], "not_observed")
        self.assertTrue(result["classification"]["backend_valid"])

    def test_diagnostics_for_another_uri_are_not_counted(self):
        code, result = self.run_probe("wrong-diagnostics")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["checks"][-1]["status"], "not_observed")

    def test_malformed_semantic_result_cannot_pass_health_gate(self):
        code, result = self.run_probe("malformed-result")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "request_error")
        self.assertTrue(result["classification"]["request_failed"])
        self.assertEqual(result["checks"][0]["status"], "protocol_error")
        self.assertEqual(result["checks"][0]["reason"], "expected_symbol_array")

    def test_startup_timeout_reports_live_server_as_starting(self):
        code, result = self.run_probe("startup-delay", "--delay", "1")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "server_starting")
        self.assertTrue(result["classification"]["server_starting"])
        self.assertFalse(result["classification"]["no_server"])
        self.assertEqual(result["lifecycle"]["initialize"], "timeout_alive")

    def test_missing_server_is_no_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "health.json"
            command = [
                sys.executable,
                str(PROBE),
                "--root",
                str(FIXTURE),
                "--file",
                PROBE_FILE,
                "--check",
                "documentSymbol",
                "--output",
                str(output),
                "--",
                "definitely-not-a-real-lsp-server",
            ]
            proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(proc.returncode, 3)
        self.assertEqual(result["status"], "no_server")
        self.assertTrue(result["classification"]["no_server"])
        self.assertEqual(result["lifecycle"]["spawn"], "command_not_found")

    def test_server_argv_redacts_common_secret_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "health.json"
            command = [
                sys.executable,
                str(PROBE),
                "--root",
                str(FIXTURE),
                "--file",
                PROBE_FILE,
                "--check",
                "documentSymbol",
                "--output",
                str(output),
                "--",
                "definitely-not-a-real-lsp-server",
                "--token",
                "super-secret-value",
                "--api-key=another-secret",
            ]
            proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
            result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(proc.returncode, 3)
        argv = result["server"]["command_argv"]
        self.assertEqual(argv[-3:], ["--token", "<redacted>", "--api-key=<redacted>"])

    def test_request_timeout_cleans_up_and_is_request_error(self):
        code, result = self.run_probe("request-timeout")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "request_error")
        self.assertTrue(result["classification"]["request_failed"])
        self.assertEqual(result["checks"][0]["status"], "timeout")
        self.assertEqual(result["lifecycle"]["initialized"], True)
        self.assertNotEqual(result["lifecycle"]["shutdown"], "not_attempted")

    @unittest.skipUnless(os.name == "posix", "the fixture uses POSIX process groups")
    def test_forked_server_helper_is_cleaned_after_parent_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "health.json"
            marker = Path(tmp) / "helper-state.txt"
            command = [
                sys.executable,
                str(PROBE),
                "--root",
                str(FIXTURE),
                "--file",
                PROBE_FILE,
                "--check",
                "documentSymbol",
                "--output",
                str(output),
                "--",
                sys.executable,
                str(FAKE_SERVER),
                "--mode",
                "fork-descendant",
                "--pid-file",
                str(marker),
            ]
            proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=10, check=False)
            result = json.loads(output.read_text(encoding="utf-8"))
            deadline = time.monotonic() + 2.0
            state = "missing"
            while time.monotonic() < deadline:
                if marker.exists():
                    state = marker.read_text(encoding="ascii")
                    if state == "terminated":
                        break
                time.sleep(0.02)
            if marker.exists():
                state = marker.read_text(encoding="ascii")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(result["status"], "healthy")
        self.assertEqual(state, "terminated")
        self.assertIn(
            result["lifecycle"]["process_group_cleanup"],
            {"graceful", "forced", "already_exited"},
        )

    def test_rpc_error_is_recorded_without_mistaking_it_for_no_server(self):
        code, result = self.run_probe("rpc-error")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "request_error")
        self.assertEqual(result["checks"][0]["status"], "rpc_error")
        self.assertEqual(result["checks"][0]["rpc_error_code"], -32603)
        self.assertFalse(result["classification"]["no_server"])
        self.assertTrue(result["classification"]["request_failed"])
        self.assertTrue(result["lifecycle"]["initialized"])

    def test_nonzero_exit_after_valid_responses_fails_health_gate(self):
        code, result = self.run_probe("exit-nonzero")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "request_error")
        self.assertEqual(result["error"], "server_exit_nonzero")
        self.assertEqual(result["lifecycle"]["exit_code"], 17)
        self.assertTrue(result["classification"]["request_failed"])

    def test_malformed_frame_is_protocol_error(self):
        code, result = self.run_probe("malformed")
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "protocol_error")
        self.assertTrue(result["classification"]["request_failed"])
        self.assertEqual(result["lifecycle"]["initialize"], "protocol_error")

    def test_navigation_checks_require_a_position(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(PROBE),
                "--root",
                str(FIXTURE),
                "--file",
                PROBE_FILE,
                "--check",
                "hover",
                "--",
                sys.executable,
                str(FAKE_SERVER),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("--position", proc.stderr)


if __name__ == "__main__":
    unittest.main()
