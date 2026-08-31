#!/usr/bin/env python3
"""Deterministic stdio LSP peer used by ``test_lsp_health_probe``.

This is deliberately a tiny test double, not a language server.  It never
opens a socket or reads files.  Modes exercise the probe's transport and
lifecycle error paths without requiring gopls in CI.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import signal
import sys
import time
from typing import Any


MODES = (
    "healthy",
    "options-capabilities",
    "empty",
    "empty-hover",
    "no-diagnostics",
    "wrong-diagnostics",
    "malformed-result",
    "request-timeout",
    "rpc-error",
    "startup-delay",
    "malformed",
    "exit-before-init",
    "fork-descendant",
    "exit-nonzero",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a deterministic fake LSP server over stdin/stdout.",
        epilog=(
            "Examples: python3 fake_lsp_server.py --mode healthy; "
            "python3 fake_lsp_server.py --mode startup-delay --delay 2"
        ),
    )
    parser.add_argument("--mode", choices=MODES, default="healthy")
    parser.add_argument("--delay", type=float, default=2.0, help="startup delay in seconds")
    parser.add_argument("--pid-file", type=Path, help="marker path for fork-descendant mode")
    return parser.parse_args()


def read_message() -> dict[str, Any] | None:
    headers: dict[str, str] = {}
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return None
        if line in (b"\r\n", b"\n"):
            break
        if b":" not in line:
            return None
        name, value = line.decode("ascii", errors="replace").split(":", 1)
        headers[name.strip().lower()] = value.strip()
    try:
        length = int(headers["content-length"])
    except (KeyError, ValueError):
        return None
    body = sys.stdin.buffer.read(length)
    if len(body) != length:
        return None
    try:
        message = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return message if isinstance(message, dict) else None


def send(message: dict[str, Any]) -> None:
    body = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sys.stdout.buffer.write(f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body)
    sys.stdout.buffer.flush()


def response(request_id: Any, result: Any = None, error: dict[str, Any] | None = None) -> None:
    payload: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id}
    payload["error" if error is not None else "result"] = error if error is not None else result
    send(payload)


def initialize_result(options_capabilities: bool = False) -> dict[str, Any]:
    provider = {} if options_capabilities else True
    return {
        "capabilities": {
            "documentSymbolProvider": provider,
            "definitionProvider": provider,
            "referencesProvider": provider,
            "hoverProvider": provider,
            "workspaceSymbolProvider": False,
        },
        "serverInfo": {"name": "fake-lsp", "version": "test"},
    }


def semantic_result(method: str, mode: str) -> Any:
    if mode == "empty":
        return [] if method != "textDocument/hover" else None
    if mode == "empty-hover" and method == "textDocument/hover":
        return {"contents": []}
    if mode == "malformed-result":
        return "not-a-valid-lsp-result"
    if method == "textDocument/documentSymbol":
        return [{
            "name": "Save",
            "kind": 12,
            "range": {
                "start": {"line": 0, "character": 0},
                "end": {"line": 0, "character": 4},
            },
        }]
    if method == "textDocument/definition":
        return [{
            "uri": "file:///fixture/definition.go",
            "range": {
                "start": {"line": 1, "character": 2},
                "end": {"line": 1, "character": 6},
            },
        }]
    if method == "textDocument/references":
        return [{
            "uri": "file:///fixture/call.go",
            "range": {
                "start": {"line": 2, "character": 4},
                "end": {"line": 2, "character": 8},
            },
        }]
    if method == "textDocument/hover":
        return {"contents": [{"language": "go", "value": "func Save()"}]}
    return None


def run(args: argparse.Namespace) -> int:
    initialized = False
    while True:
        message = read_message()
        if message is None:
            return 0
        method = message.get("method")
        request_id = message.get("id")
        if method == "initialize":
            if args.mode == "exit-before-init":
                return 17
            if args.mode == "fork-descendant":
                if os.name != "posix" or args.pid_file is None:
                    return 19

                def mark_terminated(_signum: int, _frame: Any) -> None:
                    args.pid_file.write_text("terminated", encoding="ascii")
                    os._exit(0)

                child = os.fork()
                if child == 0:
                    signal.signal(signal.SIGTERM, mark_terminated)
                    args.pid_file.write_text(f"alive:{os.getpid()}", encoding="ascii")
                    while True:
                        time.sleep(1)
            if args.mode == "startup-delay":
                time.sleep(max(0.0, args.delay))
            if args.mode == "malformed":
                sys.stdout.buffer.write(b"Content-Length: nope\r\n\r\n{}")
                sys.stdout.buffer.flush()
                return 0
            # Exercise the client's request handler before returning initialize.
            send({"jsonrpc": "2.0", "id": 9001, "method": "workspace/configuration", "params": {"items": []}})
            configuration = read_message()
            if configuration is None:
                return 18
            response(request_id, initialize_result(args.mode == "options-capabilities"))
            continue
        if method == "initialized":
            initialized = True
            send({"jsonrpc": "2.0", "method": "window/logMessage", "params": {"type": 3, "message": "ready"}})
            continue
        if method == "textDocument/didOpen":
            if initialized and args.mode != "no-diagnostics":
                params = message.get("params")
                text_document = params.get("textDocument") if isinstance(params, dict) else None
                target_uri = (
                    text_document.get("uri")
                    if isinstance(text_document, dict) and isinstance(text_document.get("uri"), str)
                    else "file:///fixture/file.go"
                )
                if args.mode == "wrong-diagnostics":
                    target_uri = "file:///fixture/other.go"
                send({
                    "jsonrpc": "2.0",
                    "method": "textDocument/publishDiagnostics",
                    "params": {"uri": target_uri, "diagnostics": []},
                })
            continue
        if method == "shutdown":
            response(request_id, None)
            continue
        if method == "exit":
            return 17 if args.mode == "exit-nonzero" else 0
        if request_id is not None and isinstance(method, str) and method.startswith("textDocument/"):
            if args.mode == "request-timeout":
                continue
            if args.mode == "rpc-error":
                response(request_id, error={"code": -32603, "message": "synthetic failure"})
            else:
                response(request_id, semantic_result(method, args.mode))
            continue
        if request_id is not None:
            response(request_id, None)


if __name__ == "__main__":
    sys.exit(run(parse_args()))
