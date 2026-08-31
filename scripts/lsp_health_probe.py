#!/usr/bin/env python3
"""Run a small, direct Language Server Protocol health probe.

Definition:
    Start a caller-supplied language server over stdio, perform the LSP
    initialize/didOpen lifecycle, and issue a small set of read-only requests.
    The probe deliberately does not import Pi, install a server, access the
    network, or implement a syntax-tree fallback.  It is a backend/lifecycle
    check, not an Agent efficacy benchmark.

Parameters:
    --root PATH                  Workspace root (required).
    --file PATH                  UTF-8 file relative to --root (required).
    --position LINE:COLUMN       1-based position for navigation checks.
    --check NAME                 Repeatable check: documentSymbol, definition,
                                 references, hover, or diagnostics.  If omitted,
                                 the four request checks are run.
    --language-id ID             LSP language id (otherwise inferred from suffix).
    --startup-timeout SECONDS    Initialize deadline (default: 60).
    --request-timeout SECONDS    Individual request deadline (default: 10).
    --diagnostics-wait SECONDS   Bounded wait for publishDiagnostics (default: 2).
    --output PATH                Atomically write the JSON result to PATH.
    -- SERVER [ARGS...]          Server argv, passed directly without a shell.

Outputs and exit codes:
    A redacted JSON result on stdout, or at --output.  Exit 0 means the
    lifecycle and requested semantic checks passed; exit 3 means a health gate
    failed (missing server, startup/request timeout, unsupported/empty result,
    or RPC error); exit 1 means invalid probe input or a local I/O/protocol
    setup error.  ``fallback`` is always ``not_applicable`` here: tree-sitter
    fallback can only be measured by a separate Agent adapter probe.

Examples:
    python3 scripts/lsp_health_probe.py --root fixtures/go-navigation \
      --file internal/domain/order.go --position 13:3 \
      --check documentSymbol --check definition --check references --check hover \
      --output artifacts/lsp-health.json -- gopls serve

    python3 scripts/lsp_health_probe.py --root fixtures/go-navigation \
      --file internal/domain/order.go --check documentSymbol -- \
      python3 ../../tests/fixtures/fake_lsp_server.py --mode healthy
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import queue
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Iterable


CHECK_NAMES = ("documentSymbol", "definition", "references", "hover", "diagnostics")
POSITION_CHECKS = frozenset(("definition", "references", "hover"))
CHECK_METHODS = {
    "documentSymbol": "textDocument/documentSymbol",
    "definition": "textDocument/definition",
    "references": "textDocument/references",
    "hover": "textDocument/hover",
}
CAPABILITY_KEYS = {
    "documentSymbol": "documentSymbolProvider",
    "definition": "definitionProvider",
    "references": "referencesProvider",
    "hover": "hoverProvider",
}
DEFAULT_CHECKS = ("documentSymbol", "definition", "references", "hover")
MAX_FRAME_BYTES = 16 * 1024 * 1024
STDERR_LIMIT = 64 * 1024
EXIT_OK = 0
EXIT_INPUT = 1
EXIT_GATE = 3


class ProbeInputError(ValueError):
    """Raised when a caller supplied path, position, or argv is invalid."""


class PeerClosed(RuntimeError):
    """Raised when the server closes stdout before a requested response."""


class ProtocolError(RuntimeError):
    """Raised for malformed LSP framing or JSON messages."""


class ProbeArgumentParser(argparse.ArgumentParser):
    """Use the repository's exit-1 convention for argument errors."""

    def error(self, message: str) -> None:  # pragma: no cover - argparse path
        raise ProbeInputError(message)


def positive_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if not math.isfinite(parsed) or parsed <= 0:
        raise argparse.ArgumentTypeError("must be a finite number greater than zero")
    return parsed


def nonnegative_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if not math.isfinite(parsed) or parsed < 0:
        raise argparse.ArgumentTypeError("must be a finite non-negative number")
    return parsed


def parse_position(value: str) -> tuple[int, int]:
    """Parse a friendly 1-based ``LINE:COLUMN`` position."""
    parts = value.split(":")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("position must be LINE:COLUMN (1-based)")
    try:
        line, column = (int(part) for part in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("line and column must be integers") from exc
    if line < 1 or column < 1:
        raise argparse.ArgumentTypeError("line and column must be at least 1")
    return line - 1, column - 1


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = ProbeArgumentParser(
        prog="lsp_health_probe.py",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Probe a caller-supplied LSP server directly over stdio.",
        epilog=(
            "Outputs: redacted JSON; exit 0=healthy, 3=health-gate failure, "
            "1=input/I/O/protocol setup error.\n\n"
            "Examples:\n"
            "  python3 scripts/lsp_health_probe.py --root fixtures/go-navigation "
            "--file internal/domain/order.go --position 13:3 -- gopls serve\n"
            "  python3 scripts/lsp_health_probe.py --root fixtures/go-navigation "
            "--file internal/domain/order.go --check documentSymbol -- "
            "python3 ../../tests/fixtures/fake_lsp_server.py --mode healthy"
        ),
    )
    parser.add_argument("--root", required=True, type=Path, help="workspace root")
    parser.add_argument("--file", required=True, type=str, help="UTF-8 file relative to root")
    parser.add_argument(
        "--position",
        type=parse_position,
        help="1-based LINE:COLUMN for definition/references/hover",
    )
    parser.add_argument(
        "--check",
        action="append",
        choices=CHECK_NAMES,
        dest="checks",
        help="read-only check (repeatable; default: documentSymbol, definition, references, hover)",
    )
    parser.add_argument("--language-id", help="LSP language id; infer from file suffix when omitted")
    parser.add_argument(
        "--startup-timeout",
        type=positive_float,
        default=60.0,
        metavar="SECONDS",
        help="initialize deadline (default: 60)",
    )
    parser.add_argument(
        "--request-timeout",
        type=positive_float,
        default=10.0,
        metavar="SECONDS",
        help="individual request deadline (default: 10)",
    )
    parser.add_argument(
        "--diagnostics-wait",
        type=nonnegative_float,
        default=2.0,
        metavar="SECONDS",
        help="bounded publishDiagnostics wait (default: 2)",
    )
    parser.add_argument("--output", type=Path, help="atomically write result JSON to this path")
    parser.add_argument(
        "server_command",
        nargs=argparse.REMAINDER,
        metavar="-- SERVER [ARGS...]",
        help="a literal argv after --; no shell is used",
    )
    args = parser.parse_args(argv)
    command = list(args.server_command)
    if command and command[0] == "--":
        command.pop(0)
    if not command:
        raise ProbeInputError("server command is required after '--'")
    if any("\x00" in item for item in command):
        raise ProbeInputError("server command contains a NUL byte")
    args.server_command = command
    args.checks = tuple(dict.fromkeys(args.checks or DEFAULT_CHECKS))
    if POSITION_CHECKS.intersection(args.checks) and args.position is None:
        raise ProbeInputError("--position LINE:COLUMN is required for navigation checks")
    return args


def infer_language_id(path: Path) -> str:
    suffix = path.suffix.lower()
    return {
        ".go": "go",
        ".py": "python",
        ".js": "javascript",
        ".jsx": "javascriptreact",
        ".ts": "typescript",
        ".tsx": "typescriptreact",
        ".rs": "rust",
        ".java": "java",
        ".rb": "ruby",
        ".json": "json",
    }.get(suffix, "plaintext")


def validate_workspace(root_arg: Path, file_arg: str) -> tuple[Path, Path, str]:
    root = root_arg.expanduser().resolve()
    if not root.is_dir():
        raise ProbeInputError(f"workspace root is not a directory: {root_arg}")
    relative = Path(file_arg)
    if relative.is_absolute() or ".." in relative.parts:
        raise ProbeInputError("--file must be a relative path that does not contain '..'")
    candidate = root / relative
    if candidate.is_symlink():
        raise ProbeInputError("--file may not be a symlink")
    file_path = candidate.resolve()
    try:
        file_path.relative_to(root)
    except ValueError as exc:
        raise ProbeInputError("--file resolves outside --root") from exc
    if not file_path.is_file():
        raise ProbeInputError(f"probe file does not exist: {file_arg}")
    try:
        file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ProbeInputError(f"probe file is not valid UTF-8: {file_arg}") from exc
    return root, file_path, file_path.relative_to(root).as_posix()


def validate_position(file_path: Path, position: tuple[int, int] | None) -> tuple[int, int] | None:
    if position is None:
        return None
    line, character = position
    text = file_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if line >= len(lines):
        raise ProbeInputError(f"position line {line + 1} is outside {file_path.name}")
    if character > len(lines[line]):
        raise ProbeInputError(
            f"position column {character + 1} is outside line {line + 1} of {file_path.name}"
        )
    # LSP positions use UTF-16 code units.  Public fixture positions are ASCII,
    # but converting here avoids silently sending the wrong offset to other files.
    prefix = lines[line][:character]
    utf16_character = len(prefix.encode("utf-16-le")) // 2
    return line, utf16_character


def file_uri(path: Path) -> str:
    return path.resolve().as_uri()


def compact_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class JsonRpcTransport:
    """A bounded, synchronous LSP stdio transport that tolerates interleaving.

    A reader thread is used instead of ``select`` on the pipe.  The latter is
    not portable to Windows' anonymous subprocess pipes; the queue keeps the
    caller's request deadlines independent of the platform's pipe semantics.
    """

    def __init__(self, process: subprocess.Popen[bytes], max_frame_bytes: int = MAX_FRAME_BYTES):
        if process.stdout is None or process.stdin is None:
            raise ProtocolError("server stdio pipes are unavailable")
        self.process = process
        self.max_frame_bytes = max_frame_bytes
        self.buffer = bytearray()
        self._closed = threading.Event()
        self._chunks: queue.Queue[Any] = queue.Queue(maxsize=64)
        self._reader = threading.Thread(target=self._read_stdout, daemon=True)
        self._reader.start()

    def close(self) -> None:
        self._closed.set()
        if self.process.stdout is not None:
            try:
                self.process.stdout.close()
            except OSError:
                pass
        self._reader.join(timeout=0.2)

    def _offer_chunk(self, chunk: Any) -> None:
        while not self._closed.is_set():
            try:
                self._chunks.put(chunk, timeout=0.1)
                return
            except queue.Full:
                continue

    def _read_stdout(self) -> None:
        stream = self.process.stdout
        if stream is None:  # pragma: no cover - guarded by __init__
            return
        try:
            while not self._closed.is_set():
                # BufferedReader.read1 returns currently available bytes and
                # does not wait for an entire 64 KiB block.  The fallback is
                # useful for test doubles and alternate file-like objects.
                reader = getattr(stream, "read1", stream.read)
                chunk = reader(64 * 1024)
                if not chunk:
                    self._offer_chunk(None)
                    return
                self._offer_chunk(chunk)
        except Exception as exc:
            if not self._closed.is_set():
                self._offer_chunk(exc)

    def send_request(self, request_id: int, method: str, params: Any) -> None:
        self._send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})

    def send_notification(self, method: str, params: Any = None) -> None:
        payload: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            payload["params"] = params
        self._send(payload)

    def send_response(self, request_id: Any, result: Any = None, error: dict[str, Any] | None = None) -> None:
        payload: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id}
        if error is None:
            payload["result"] = result
        else:
            payload["error"] = error
        self._send(payload)

    def _send(self, payload: dict[str, Any]) -> None:
        if self.process.stdin is None:
            raise ProtocolError("server stdin is unavailable")
        body = compact_json(payload)
        frame = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body
        try:
            self.process.stdin.write(frame)
            self.process.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise PeerClosed("server stdin closed") from exc

    def read_message(self, timeout: float) -> dict[str, Any]:
        deadline = time.monotonic() + max(0.0, timeout)
        while True:
            parsed = self._try_parse()
            if parsed is not None:
                return parsed
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("timed out waiting for an LSP message")
            try:
                chunk = self._chunks.get(timeout=remaining)
            except queue.Empty:
                raise TimeoutError("timed out waiting for an LSP message")
            if not chunk:
                raise PeerClosed("server closed stdout")
            if isinstance(chunk, BaseException):
                raise PeerClosed("failed reading server stdout") from chunk
            self.buffer.extend(chunk)
            if len(self.buffer) > self.max_frame_bytes + 4096:
                raise ProtocolError("LSP frame exceeds maximum size")

    def _try_parse(self) -> dict[str, Any] | None:
        header_end = self.buffer.find(b"\r\n\r\n")
        separator_length = 4
        if header_end < 0:
            header_end = self.buffer.find(b"\n\n")
            separator_length = 2
        if header_end < 0:
            if len(self.buffer) > 64 * 1024:
                raise ProtocolError("LSP headers exceed maximum size")
            return None
        header_bytes = bytes(self.buffer[:header_end])
        headers: dict[str, str] = {}
        for raw_line in header_bytes.replace(b"\r\n", b"\n").split(b"\n"):
            if not raw_line.strip():
                continue
            if b":" not in raw_line:
                raise ProtocolError("malformed LSP header")
            name, value = raw_line.split(b":", 1)
            headers[name.decode("ascii", errors="strict").strip().lower()] = value.decode(
                "ascii", errors="strict"
            ).strip()
        raw_length = headers.get("content-length")
        if raw_length is None:
            raise ProtocolError("LSP message has no Content-Length header")
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise ProtocolError("LSP Content-Length is not an integer") from exc
        if length < 0 or length > self.max_frame_bytes:
            raise ProtocolError("LSP Content-Length is outside the allowed range")
        body_start = header_end + separator_length
        body_end = body_start + length
        if len(self.buffer) < body_end:
            return None
        body = bytes(self.buffer[body_start:body_end])
        del self.buffer[:body_end]
        try:
            message = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProtocolError("LSP message body is not valid UTF-8 JSON") from exc
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            raise ProtocolError("LSP message must be a JSON-RPC 2.0 object")
        return message


class BoundedStderr:
    """Drain stderr in a thread so a noisy server cannot deadlock on the pipe."""

    def __init__(self, stream: Any, limit: int = STDERR_LIMIT):
        self.stream = stream
        self.limit = limit
        self.total = 0
        self.digest = hashlib.sha256()
        self._thread = threading.Thread(target=self._drain, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def join(self, timeout: float = 1.0) -> None:
        self._thread.join(timeout)

    def _drain(self) -> None:
        while True:
            try:
                chunk = self.stream.read(16 * 1024)
            except (OSError, ValueError):
                return
            if not chunk:
                return
            previous_total = self.total
            self.total += len(chunk)
            remaining = self.limit - previous_total
            if remaining > 0:
                self.digest.update(chunk[:remaining])

    def result(self) -> dict[str, Any]:
        return {
            "bytes_observed": self.total,
            "sha256_prefix": self.digest.hexdigest()[:16] if self.total else None,
            "nonempty": self.total > 0,
            "raw_included": False,
        }


def redact_command(command: Iterable[str]) -> list[str]:
    """Keep reproducible bare commands while hiding paths and secret values."""
    secret_flags = {
        "--token",
        "--api-key",
        "--apikey",
        "--password",
        "--secret",
        "--access-token",
        "--auth-token",
        "--client-secret",
    }
    redacted: list[str] = []
    hide_next = False
    for index, item in enumerate(command):
        if index == 0:
            redacted.append(Path(item).name or "<empty>")
        elif hide_next:
            redacted.append("<redacted>")
            hide_next = False
        elif item in secret_flags:
            redacted.append(item)
            hide_next = True
        elif any(item.startswith(flag + "=") for flag in secret_flags):
            redacted.append(item.split("=", 1)[0] + "=<redacted>")
        elif "=" in item:
            flag, value = item.split("=", 1)
            if os.path.isabs(value):
                redacted.append(flag + "=<absolute-path>")
            else:
                redacted.append(item if len(item) <= 160 else item[:157] + "...")
        elif os.path.isabs(item):
            redacted.append("<absolute-path>")
        else:
            redacted.append(item if len(item) <= 160 else item[:157] + "...")
    return redacted


def sanitize_server_info(value: Any) -> dict[str, str] | None:
    if not isinstance(value, dict):
        return None
    output: dict[str, str] = {}
    for key in ("name", "version"):
        item = value.get(key)
        if isinstance(item, str) and item:
            # ServerInfo is informational only; avoid copying arbitrary paths.
            safe = "".join(char if char.isalnum() or char in ".-_+ " else "?" for char in item)
            output[key] = safe[:120]
    return output or None


def capability_advertised(capabilities: dict[str, Any], key: str) -> bool:
    """Treat a capability options object as advertised, including ``{}``.

    LSP provider capabilities are commonly encoded as either ``true`` or an
    options object.  An empty options object is still an affirmative provider
    declaration; using ``bool(value)`` would incorrectly classify it as
    unsupported.
    """
    value = capabilities.get(key)
    return value is True or isinstance(value, dict)


def result_count(value: Any) -> int | None:
    if value is None:
        return 0
    if isinstance(value, list):
        return len(value)
    if isinstance(value, dict):
        if isinstance(value.get("items"), list):
            return len(value["items"])
        # A non-empty hover object is one semantic result, not one field per key.
        return 1 if value else 0
    return 1


def is_lsp_position(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("line"), int)
        and not isinstance(value.get("line"), bool)
        and value["line"] >= 0
        and isinstance(value.get("character"), int)
        and not isinstance(value.get("character"), bool)
        and value["character"] >= 0
    )


def is_lsp_range(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and is_lsp_position(value.get("start"))
        and is_lsp_position(value.get("end"))
    )


def is_location(value: Any, *, allow_link: bool = False) -> bool:
    if not isinstance(value, dict):
        return False
    if isinstance(value.get("uri"), str) and is_lsp_range(value.get("range")):
        return True
    return bool(
        allow_link
        and isinstance(value.get("targetUri"), str)
        and is_lsp_range(value.get("targetRange"))
        and is_lsp_range(value.get("targetSelectionRange"))
    )


def hover_content_count(value: Any) -> int | None:
    """Return the number of non-empty hover items, or ``None`` for bad shape."""
    if isinstance(value, str):
        return 1 if value else 0
    if isinstance(value, dict):
        valid = (
            (
                value.get("kind") in {"markdown", "plaintext"}
                or isinstance(value.get("language"), str)
            )
            and isinstance(value.get("value"), str)
        )
        if not valid:
            return None
        return 1 if value["value"] else 0
    if isinstance(value, list):
        counts = [hover_content_count(item) for item in value]
        if any(count is None for count in counts):
            return None
        return sum(count for count in counts if count is not None)
    return None


def validate_result_shape(name: str, value: Any) -> tuple[bool, int, str | None]:
    """Validate the smallest response shape required by each read-only LSP call.

    A transport-level response is not enough for a health gate: a successful JSON-RPC
    reply containing a string or unrelated object must not be counted as semantic
    evidence.  The validator intentionally checks shape, not symbol correctness;
    fixture-specific precision/recall remains an oracle concern.
    """
    if name == "documentSymbol":
        if not isinstance(value, list):
            return False, 0, "expected_symbol_array"
        for item in value:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                return False, 0, "invalid_symbol_item"
            if not (is_lsp_range(item.get("range")) or is_location(item.get("location"))):
                return False, 0, "invalid_symbol_range"
        return True, len(value), None
    if name == "definition":
        if value is None:
            return True, 0, None
        values = value if isinstance(value, list) else [value]
        if not all(is_location(item, allow_link=True) for item in values):
            return False, 0, "expected_location_or_location_link"
        return True, len(values), None
    if name == "references":
        if not isinstance(value, list):
            return False, 0, "expected_location_array"
        if not all(is_location(item) for item in value):
            return False, 0, "invalid_reference_location"
        return True, len(value), None
    if name == "hover":
        if value is None:
            return True, 0, None
        if not isinstance(value, dict):
            return False, 0, "expected_hover_contents"
        count = hover_content_count(value.get("contents"))
        if count is None:
            return False, 0, "expected_hover_contents"
        return True, count, None
    return False, 0, "unknown_check"


def response_error_code(message: dict[str, Any]) -> int | None:
    error = message.get("error")
    if isinstance(error, dict) and isinstance(error.get("code"), int):
        return error["code"]
    return None


def default_server_request_result(method: str, params: Any, root_uri: str, root_name: str) -> Any:
    """Answer the small client-side request set used by common LSP servers."""
    if method == "workspace/configuration":
        items = params.get("items") if isinstance(params, dict) else None
        return [None for _ in items] if isinstance(items, list) else []
    if method == "workspace/workspaceFolders":
        return [{"uri": root_uri, "name": root_name}]
    if method in {
        "client/registerCapability",
        "client/unregisterCapability",
        "window/workDoneProgress/create",
    }:
        return None
    if method == "window/showMessageRequest":
        return None
    if method == "workspace/applyEdit":
        return {"applied": False}
    return None


def initialize_params(root: Path) -> dict[str, Any]:
    root_uri = file_uri(root)
    return {
        "processId": os.getpid(),
        "clientInfo": {"name": "lsp-health-probe", "version": "1"},
        # Keep both legacy and current root fields: several server versions
        # still inspect rootPath even though rootUri is the current field.
        "rootPath": str(root),
        "rootUri": root_uri,
        "workspaceFolders": [{"uri": root_uri, "name": root.name or "workspace"}],
        "capabilities": {
            "workspace": {"configuration": True, "workspaceFolders": True},
            "textDocument": {
                "synchronization": {"dynamicRegistration": False},
                "hover": {"dynamicRegistration": False, "contentFormat": ["markdown", "plaintext"]},
                "definition": {"dynamicRegistration": False, "linkSupport": True},
                "references": {"dynamicRegistration": False},
                "documentSymbol": {
                    "dynamicRegistration": False,
                    "hierarchicalDocumentSymbolSupport": True,
                },
                "publishDiagnostics": {"relatedInformation": True},
            },
        },
        "trace": "off",
    }


def wait_for_response(
    transport: JsonRpcTransport,
    request_id: int,
    timeout: float,
    state: dict[str, Any],
    root_uri: str,
    root_name: str,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(f"request {request_id} timed out")
        message = transport.read_message(remaining)
        if message.get("id") == request_id and ("result" in message or "error" in message):
            return message
        dispatch_message(transport, message, state, root_uri, root_name)


def dispatch_message(
    transport: JsonRpcTransport,
    message: dict[str, Any],
    state: dict[str, Any],
    root_uri: str,
    root_name: str,
) -> None:
    method = message.get("method")
    if isinstance(method, str):
        if "id" in message:
            state["server_requests"].append(method)
            result = default_server_request_result(method, message.get("params"), root_uri, root_name)
            transport.send_response(message.get("id"), result=result)
        else:
            state["notifications"] += 1
            if method == "textDocument/publishDiagnostics":
                params = message.get("params")
                if (
                    isinstance(params, dict)
                    and params.get("uri") == state.get("target_uri")
                    and isinstance(params.get("diagnostics"), list)
                ):
                    state["diagnostics_seen"] = len(params["diagnostics"])
            elif method not in state["known_notifications"]:
                state["unknown_notifications"] += 1
        return
    state["unexpected_messages"] += 1


def make_check(name: str, method: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "name": name,
        "method": method,
        "status": "not_run",
        "elapsed_ms": 0,
        "result_count": None,
        "capability_advertised": None,
        "rpc_error_code": None,
    }
    return result


def mark_remaining_not_run(checks: list[dict[str, Any]], reason: str) -> None:
    for check in checks:
        if check["status"] == "not_run":
            check["status"] = "not_run"
            check["reason"] = reason


def initial_result(command: list[str], relative_file: str, language_id: str) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "status": "protocol_error",
        "classification": {
            "backend": "direct-lsp",
            "backend_valid": False,
            "fallback": "not_applicable",
            "server_starting": False,
            "no_server": False,
            "request_failed": False,
        },
        "server": {
            "program": Path(command[0]).name or "<empty>",
            "command_argv": redact_command(command),
            "server_info": None,
        },
        "workspace": {
            "root_role": "probe-root",
            "file": relative_file,
            "language_id": language_id,
        },
        "lifecycle": {
            "spawn": "not_attempted",
            "initialize": "not_attempted",
            "initialized": False,
            "shutdown": "not_attempted",
            "process_group_cleanup": "not_attempted",
            "exit_code": None,
            "spawn_ms": None,
            "initialize_ms": None,
            "shutdown_ms": None,
            "total_ms": None,
        },
        "capabilities": {},
        "checks": [],
        "stderr": {
            "bytes_observed": 0,
            "sha256_prefix": None,
            "nonempty": False,
            "raw_included": False,
        },
        "messages": {
            "notifications": 0,
            "server_requests": 0,
            "unknown_notifications": 0,
            "unexpected_messages": 0,
        },
    }


def process_group_for(process: subprocess.Popen[bytes]) -> int | None:
    """Return a safe dedicated POSIX process-group id, if one is available."""
    if os.name != "posix":
        return None
    candidate = process.pid
    try:
        group = os.getpgid(process.pid)
        # Never allow a failed/late lookup to turn into a signal to this probe.
        return group if group != os.getpgrp() else None
    except OSError:
        # ``start_new_session=True`` makes the child PID its process-group ID.
        # Keep that captured ID when a very short-lived leader disappears
        # between Popen and getpgid; a forked helper may still be alive there.
        return candidate if candidate != os.getpgrp() else None


def process_group_exists(group: int | None) -> bool:
    if os.name != "posix" or group is None or group == os.getpgrp():
        return False
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # A group we cannot inspect is conservatively treated as live; this
        # avoids claiming cleanup succeeded without being able to verify it.
        return True
    except OSError:
        return False
    return True


def terminate_process(
    process: subprocess.Popen[bytes],
    grace_seconds: float = 1.0,
    process_group_id: int | None = None,
) -> str:
    """Terminate the server and any descendants in its dedicated process group.

    The group id is captured immediately after spawn and is still cleaned when
    the direct child has already exited; otherwise a forked server helper can
    keep the stdio pipe open indefinitely and survive the probe.
    """
    group = process_group_id if process_group_id is not None else process_group_for(process)
    parent_alive = process.poll() is None
    group_alive = process_group_exists(group)
    if not parent_alive and not group_alive:
        return "already_exited"

    term_sent = False
    if group_alive and group is not None:
        try:
            os.killpg(group, signal.SIGTERM)
            term_sent = True
        except OSError:
            group_alive = process_group_exists(group)
    if parent_alive and not term_sent:
        try:
            process.terminate()
            term_sent = True
        except OSError:
            pass

    deadline = time.monotonic() + max(0.0, grace_seconds)
    while time.monotonic() < deadline:
        parent_alive = process.poll() is None
        group_alive = process_group_exists(group)
        if not parent_alive and not group_alive:
            return "graceful" if term_sent else "already_exited"
        time.sleep(0.01)

    parent_alive = process.poll() is None
    group_alive = process_group_exists(group)
    forced_sent = False
    if group_alive and group is not None:
        try:
            os.killpg(group, signal.SIGKILL)
            forced_sent = True
        except OSError:
            pass
    if parent_alive and not forced_sent:
        try:
            process.kill()
            forced_sent = True
        except OSError:
            pass
    try:
        process.wait(timeout=max(0.0, grace_seconds))
    except subprocess.TimeoutExpired:
        return "forced_timeout"
    return "forced" if forced_sent else ("graceful" if term_sent else "already_exited")


def graceful_shutdown(
    transport: JsonRpcTransport,
    process: subprocess.Popen[bytes],
    state: dict[str, Any],
    root_uri: str,
    root_name: str,
    request_timeout: float,
    process_group_id: int | None = None,
) -> str:
    if process.poll() is not None:
        return "already_exited"
    try:
        request_id = state["next_id"]
        state["next_id"] += 1
        transport.send_request(request_id, "shutdown", None)
        wait_for_response(transport, request_id, min(request_timeout, 2.0), state, root_uri, root_name)
        transport.send_notification("exit")
        process.wait(timeout=1.0)
        return "graceful"
    except (OSError, PeerClosed, ProtocolError, TimeoutError):
        return terminate_process(process, process_group_id=process_group_id)


def run_probe(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    root, file_path, relative_file = validate_workspace(args.root, args.file)
    lsp_position = validate_position(file_path, args.position)
    language_id = args.language_id or infer_language_id(file_path)
    text = file_path.read_text(encoding="utf-8")
    uri = file_uri(file_path)
    root_uri = file_uri(root)
    root_name = root.name or "workspace"
    result = initial_result(args.server_command, relative_file, language_id)
    result["checks"] = [make_check(name, CHECK_METHODS.get(name)) for name in args.checks]
    started_at = time.monotonic()
    process: subprocess.Popen[bytes] | None = None
    process_group_id: int | None = None
    transport: JsonRpcTransport | None = None
    stderr_capture: BoundedStderr | None = None
    state: dict[str, Any] = {
        "next_id": 1,
        "notifications": 0,
        "server_requests": [],
        "unknown_notifications": 0,
        "unexpected_messages": 0,
        "diagnostics_seen": None,
        "target_uri": uri,
        "known_notifications": {
            "window/logMessage",
            "window/showMessage",
            "telemetry/event",
            "$/progress",
            "textDocument/publishDiagnostics",
        },
    }
    try:
        spawn_started = time.monotonic()
        try:
            process = subprocess.Popen(
                args.server_command,
                cwd=root,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                shell=False,
                close_fds=True,
                start_new_session=(os.name == "posix"),
            )
        except (FileNotFoundError, PermissionError, OSError) as exc:
            result["status"] = "no_server"
            result["classification"].update(no_server=True)
            result["lifecycle"].update(
                spawn="command_not_found" if isinstance(exc, FileNotFoundError) else "spawn_error",
                spawn_ms=round((time.monotonic() - spawn_started) * 1000, 3),
            )
            return result, EXIT_GATE
        process_group_id = process_group_for(process)
        result["lifecycle"]["spawn"] = "ok"
        result["lifecycle"]["spawn_ms"] = round((time.monotonic() - spawn_started) * 1000, 3)
        assert process.stderr is not None
        stderr_capture = BoundedStderr(process.stderr)
        stderr_capture.start()
        transport = JsonRpcTransport(process)

        initialize_started = time.monotonic()
        request_id = state["next_id"]
        state["next_id"] += 1
        transport.send_request(request_id, "initialize", initialize_params(root))
        try:
            initialize_response = wait_for_response(
                transport, request_id, args.startup_timeout, state, root_uri, root_name
            )
        except TimeoutError:
            alive = process.poll() is None
            result["lifecycle"].update(
                initialize="timeout_alive" if alive else "timeout_exited",
                initialize_ms=round((time.monotonic() - initialize_started) * 1000, 3),
            )
            if alive:
                result["status"] = "server_starting"
                result["classification"].update(server_starting=True)
            else:
                result["status"] = "no_server"
                result["classification"].update(no_server=True)
            return result, EXIT_GATE
        except PeerClosed:
            result["lifecycle"].update(
                initialize="peer_closed",
                initialize_ms=round((time.monotonic() - initialize_started) * 1000, 3),
            )
            result["status"] = "no_server"
            result["classification"].update(no_server=True)
            return result, EXIT_GATE
        except ProtocolError:
            result["lifecycle"].update(
                initialize="protocol_error",
                initialize_ms=round((time.monotonic() - initialize_started) * 1000, 3),
            )
            result["status"] = "protocol_error"
            result["classification"].update(request_failed=True)
            return result, EXIT_GATE
        result["lifecycle"]["initialize_ms"] = round((time.monotonic() - initialize_started) * 1000, 3)
        if "error" in initialize_response:
            result["lifecycle"]["initialize"] = "rpc_error"
            result["status"] = "request_error"
            result["classification"].update(request_failed=True)
            return result, EXIT_GATE
        init_result = initialize_response.get("result")
        if not isinstance(init_result, dict):
            result["lifecycle"]["initialize"] = "invalid_result"
            result["status"] = "protocol_error"
            result["classification"].update(request_failed=True)
            return result, EXIT_GATE
        result["lifecycle"]["initialize"] = "ok"
        result["lifecycle"]["initialized"] = True
        result["server"]["server_info"] = sanitize_server_info(init_result.get("serverInfo"))
        capabilities = init_result.get("capabilities")
        if not isinstance(capabilities, dict):
            capabilities = {}
        result["capabilities"] = {
            key: capability_advertised(capabilities, key)
            for key in (
                "documentSymbolProvider",
                "definitionProvider",
                "referencesProvider",
                "hoverProvider",
                "workspaceSymbolProvider",
                "diagnosticProvider",
            )
        }
        transport.send_notification("initialized", {})
        transport.send_notification(
            "textDocument/didOpen",
            {
                "textDocument": {
                    "uri": uri,
                    "languageId": language_id,
                    "version": 1,
                    "text": text,
                }
            },
        )

        fatal_request = False
        for check in result["checks"]:
            name = check["name"]
            if name == "diagnostics":
                continue
            capability_key = CAPABILITY_KEYS[name]
            advertised = capability_advertised(capabilities, capability_key)
            check["capability_advertised"] = advertised
            if not advertised:
                check["status"] = "unsupported"
                check["reason"] = "capability_not_advertised"
                continue
            params: dict[str, Any] = {"textDocument": {"uri": uri}}
            if name != "documentSymbol":
                # ``parse_args`` requires a position for all navigation checks;
                # document symbols intentionally use only the document URI.
                assert lsp_position is not None
                line, character = lsp_position
                params["position"] = {"line": line, "character": character}
            if name == "references":
                params["context"] = {"includeDeclaration": True}
            request_started = time.monotonic()
            request_id = state["next_id"]
            state["next_id"] += 1
            try:
                transport.send_request(request_id, CHECK_METHODS[name], params)
                response = wait_for_response(
                    transport, request_id, args.request_timeout, state, root_uri, root_name
                )
            except TimeoutError:
                check["status"] = "timeout"
                check["reason"] = "request_deadline"
                fatal_request = True
                check["elapsed_ms"] = round((time.monotonic() - request_started) * 1000, 3)
                mark_remaining_not_run(result["checks"], "previous_request_failed")
                break
            except PeerClosed:
                check["status"] = "server_closed"
                check["reason"] = "stdout_closed"
                fatal_request = True
                check["elapsed_ms"] = round((time.monotonic() - request_started) * 1000, 3)
                mark_remaining_not_run(result["checks"], "previous_request_failed")
                break
            except ProtocolError:
                check["status"] = "protocol_error"
                check["reason"] = "malformed_response"
                fatal_request = True
                check["elapsed_ms"] = round((time.monotonic() - request_started) * 1000, 3)
                mark_remaining_not_run(result["checks"], "previous_request_failed")
                break
            check["elapsed_ms"] = round((time.monotonic() - request_started) * 1000, 3)
            if "error" in response:
                check["status"] = "rpc_error"
                check["rpc_error_code"] = response_error_code(response)
                check["reason"] = "json_rpc_error"
                fatal_request = True
                mark_remaining_not_run(result["checks"], "previous_request_failed")
                break
            value = response.get("result")
            valid_shape, count, shape_reason = validate_result_shape(name, value)
            check["result_count"] = count
            if not valid_shape:
                check["status"] = "protocol_error"
                check["reason"] = shape_reason or "invalid_result_shape"
                fatal_request = True
                mark_remaining_not_run(result["checks"], "previous_request_failed")
                break
            check["status"] = "empty" if count == 0 else "ok"

        diagnostics_checks = [check for check in result["checks"] if check["name"] == "diagnostics"]
        if diagnostics_checks and not fatal_request:
            check = diagnostics_checks[0]
            diagnostics_started = time.monotonic()
            deadline = diagnostics_started + args.diagnostics_wait
            while state["diagnostics_seen"] is None and time.monotonic() < deadline:
                try:
                    message = transport.read_message(max(0.0, deadline - time.monotonic()))
                except (TimeoutError, PeerClosed, ProtocolError):
                    break
                dispatch_message(transport, message, state, root_uri, root_name)
            check["capability_advertised"] = capability_advertised(
                capabilities, "diagnosticProvider"
            ) or state["diagnostics_seen"] is not None
            check["elapsed_ms"] = round((time.monotonic() - diagnostics_started) * 1000, 3)
            if state["diagnostics_seen"] is None:
                check["status"] = "not_observed"
                check["reason"] = "no_publishDiagnostics_before_deadline"
            else:
                check["status"] = "ok"
                check["result_count"] = state["diagnostics_seen"]

        semantic_checks = [check for check in result["checks"] if check["name"] != "diagnostics"]
        semantic_pass = bool(semantic_checks) and all(check["status"] == "ok" for check in semantic_checks)
        diagnostics_pass = all(
            check["status"] == "ok"
            for check in result["checks"]
            if check["name"] == "diagnostics"
        )
        result["classification"]["backend_valid"] = semantic_pass
        if fatal_request:
            result["status"] = "request_error"
            result["classification"]["request_failed"] = True
        elif not semantic_pass or not diagnostics_pass:
            result["status"] = "partial"
        else:
            result["status"] = "healthy"
        return result, EXIT_OK if result["status"] == "healthy" else EXIT_GATE
    except (PeerClosed, ProtocolError) as exc:
        result["status"] = "protocol_error"
        result["classification"]["request_failed"] = True
        result["error"] = type(exc).__name__
        return result, EXIT_GATE
    finally:
        shutdown_started = time.monotonic()
        if process is not None:
            if transport is not None and result["lifecycle"]["initialized"]:
                result["lifecycle"]["shutdown"] = graceful_shutdown(
                    transport,
                    process,
                    state,
                    root_uri,
                    root_name,
                    args.request_timeout,
                    process_group_id,
                )
            elif process.poll() is None:
                result["lifecycle"]["shutdown"] = terminate_process(
                    process, process_group_id=process_group_id
                )
            else:
                result["lifecycle"]["shutdown"] = "already_exited"
            # A server may fork helpers which outlive the direct child.  Run
            # the group cleanup unconditionally, but keep protocol shutdown
            # separate so a successful LSP shutdown is not misreported.
            result["lifecycle"]["process_group_cleanup"] = terminate_process(
                process, process_group_id=process_group_id
            )
            result["lifecycle"]["exit_code"] = process.returncode
        if transport is not None:
            transport.close()
        if stderr_capture is not None:
            stderr_capture.join()
            result["stderr"] = stderr_capture.result()
        result["messages"]["notifications"] = state["notifications"]
        result["messages"]["server_requests"] = len(state["server_requests"])
        result["messages"]["unknown_notifications"] = state["unknown_notifications"]
        result["messages"]["unexpected_messages"] = state["unexpected_messages"]
        result["lifecycle"]["shutdown_ms"] = (
            round((time.monotonic() - shutdown_started) * 1000, 3) if process is not None else None
        )
        result["lifecycle"]["total_ms"] = round((time.monotonic() - started_at) * 1000, 3)


def write_result(result: dict[str, Any], output: Path | None) -> None:
    serialized = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if output is None:
        sys.stdout.write(serialized)
        return
    destination = output.expanduser()
    current = destination
    while True:
        if current.is_symlink():
            raise ProbeInputError(f"--output path may not contain a symlink: {current}")
        if current.parent == current:
            break
        current = current.parent
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=destination.parent, prefix=f".{destination.name}.", delete=False
    ) as handle:
        temporary = Path(handle.name)
        handle.write(serialized)
    try:
        os.replace(temporary, destination)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise
    print(f"wrote {destination.name}")


def normalize_exit_code(result: dict[str, Any], exit_code: int) -> int:
    """Treat an unexpected non-zero server exit as a failed health gate."""
    server_exit = result.get("lifecycle", {}).get("exit_code")
    if (
        server_exit not in (None, 0)
        and result.get("status") in {"healthy", "partial"}
    ):
        result["status"] = "request_error"
        result["classification"]["request_failed"] = True
        result["error"] = "server_exit_nonzero"
        return EXIT_GATE
    return exit_code


def main(argv: list[str] | None = None) -> int:
    try:
        args = parse_args(argv)
        result, exit_code = run_probe(args)
        exit_code = normalize_exit_code(result, exit_code)
        write_result(result, args.output)
        return exit_code
    except ProbeInputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_INPUT
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_INPUT


if __name__ == "__main__":
    sys.exit(main())
