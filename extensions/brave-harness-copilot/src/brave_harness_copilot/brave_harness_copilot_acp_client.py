"""JSON-RPC client for ``copilot --acp`` over stdio."""

from __future__ import annotations

import json
import logging
import subprocess
import threading
from collections.abc import Callable
from typing import Any

from brave_agents_sdk.harness_protocol_error import HarnessProtocolError
from brave_agents_sdk.harness_unavailable_error import HarnessUnavailableError
from brave_agents_sdk.stderr_tail import StderrTail

logger = logging.getLogger(__name__)

PROTOCOL_VERSION = 1
METHOD_NOT_FOUND = -32601
INTERNAL_ERROR = -32603
_JSON_RPC = "2.0"

NotificationHandler = Callable[[str, dict[str, Any]], None]
ServerRequestHandler = Callable[[str, dict[str, Any]], dict[str, Any]]


class PendingResponse:
    """One request that waits for its response."""

    def __init__(self, method: str) -> None:
        self._method = method
        self._done = threading.Event()
        self._result: dict[str, Any] = {}
        self._error: str | None = None

    @property
    def done(self) -> bool:
        """Return True once the response arrived or the process ended."""
        return self._done.is_set()

    def resolve(self, result: dict[str, Any], error: str | None) -> None:
        self._result = result
        self._error = error
        self._done.set()

    def wait(self, timeout: float) -> dict[str, Any]:
        """Return the result. Raise TimeoutError when no response arrives in time.

        Raises:
            TimeoutError: When the response is not ready within ``timeout`` seconds.
            HarnessProtocolError: When the server answered with an error.
        """
        if not self._done.wait(timeout):
            raise TimeoutError(self._method)
        if self._error is not None:
            raise HarnessProtocolError(f"copilot ACP {self._method} failed: {self._error}")
        return self._result


class CopilotAcpClient:
    """Speaks JSON-RPC 2.0 with one ``copilot --acp`` process.

    One reader thread routes responses, notifications, and server requests.
    Server requests run on their own threads, so a slow answer does not block
    the stream.

    Args:
        executable: Full path of the Copilot CLI.
    """

    def __init__(self, executable: str) -> None:
        self._executable = executable
        self._process: subprocess.Popen[bytes] | None = None
        self._reader_thread: threading.Thread | None = None
        self._stderr: StderrTail | None = None
        self._next_id = 1
        self._pending: dict[int, PendingResponse] = {}
        self._write_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._notification_handler: NotificationHandler | None = None
        self._server_request_handler: ServerRequestHandler | None = None
        self._alive = False

    @property
    def alive(self) -> bool:
        """Return True while the process is running and its stream is open."""
        return self._alive

    def set_notification_handler(self, handler: NotificationHandler | None) -> None:
        """Set the callback for ``session/update`` and other notifications."""
        self._notification_handler = handler

    def set_server_request_handler(self, handler: ServerRequestHandler | None) -> None:
        """Set the callback that answers requests from the server.

        The handler returns the JSON-RPC result. Raise ``KeyError`` for an
        unknown method, which the client answers with method-not-found.
        """
        self._server_request_handler = handler

    def start(self) -> None:
        """Start the process and the reader thread.

        Raises:
            HarnessUnavailableError: When the process cannot start.
        """
        try:
            process = subprocess.Popen(
                [self._executable, "--acp"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            raise HarnessUnavailableError(
                f"cannot start {self._executable} --acp: {exc}. "
                "fix: install the Copilot CLI and run its login."
            ) from exc
        self._process = process
        self._stderr = StderrTail(process.stderr)
        self._stderr.start()
        self._alive = True
        self._reader_thread = threading.Thread(target=self._read_loop, name="copilot-acp-reader", daemon=True)
        self._reader_thread.start()

    def request(self, method: str, params: dict[str, Any], timeout: float) -> dict[str, Any]:
        """Send a request and wait for its result.

        Raises:
            HarnessUnavailableError: When the process is not running.
            HarnessProtocolError: When the server answers with an error or exits.
            TimeoutError: When no response arrives in ``timeout`` seconds.
        """
        pending = self.send_request(method, params)
        return pending.wait(timeout)

    def send_request(self, method: str, params: dict[str, Any]) -> PendingResponse:
        """Send a request and return a handle that waits for its result."""
        with self._state_lock:
            request_id = self._next_id
            self._next_id += 1
            pending = PendingResponse(method)
            if not self._alive:
                raise HarnessProtocolError(
                    f"copilot ACP process is not running. fix: retry the prompt.{self._stderr_hint()}"
                )
            self._pending[request_id] = pending
        self._write({"jsonrpc": _JSON_RPC, "id": request_id, "method": method, "params": params})
        return pending

    def notify(self, method: str, params: dict[str, Any]) -> None:
        """Send a notification. No response is expected."""
        self._write({"jsonrpc": _JSON_RPC, "method": method, "params": params})

    def stop(self) -> None:
        """Stop the process. Safe to call more than once."""
        process = self._process
        self._process = None
        if process is None:
            return
        self._alive = False
        try:
            process.stdin.close()
        except (OSError, ValueError):
            logger.debug("copilot ACP stdin already closed")
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        reader = self._reader_thread
        if reader is not None and reader is not threading.current_thread():
            reader.join(timeout=5)
        self._reader_thread = None

    def _write(self, message: dict[str, Any]) -> None:
        process = self._process
        if process is None or not self._alive:
            raise HarnessProtocolError(
                f"copilot ACP process is not running. fix: retry the prompt.{self._stderr_hint()}"
            )
        data = (json.dumps(message) + "\n").encode("utf-8")
        with self._write_lock:
            try:
                process.stdin.write(data)
                process.stdin.flush()
            except OSError as exc:
                self._alive = False
                raise HarnessProtocolError(
                    f"copilot ACP write failed: {exc}. fix: retry the prompt."
                ) from exc

    def _read_loop(self) -> None:
        process = self._process
        for raw in iter(process.stdout.readline, b""):
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError as exc:
                logger.warning("copilot ACP sent invalid JSON: %s", line[:200])
                logger.debug("parse error: %s", exc)
                continue
            try:
                self._route(message)
            except Exception:
                logger.exception("copilot ACP message handler failed for %s", message.get("method"))
        self._fail_pending()

    def _route(self, message: dict[str, Any]) -> None:
        method = message.get("method")
        if method is None:
            self._resolve_response(message)
        elif "id" in message:
            threading.Thread(target=self._answer_server_request, args=(message,), daemon=True).start()
        elif self._notification_handler is not None:
            self._notification_handler(method, message.get("params") or {})

    def _resolve_response(self, message: dict[str, Any]) -> None:
        with self._state_lock:
            pending = self._pending.pop(message.get("id"), None)
        if pending is None:
            return
        error = message.get("error")
        if error is not None:
            pending.resolve({}, str(error.get("message", error)))
        else:
            pending.resolve(message.get("result") or {}, None)

    def _answer_server_request(self, message: dict[str, Any]) -> None:
        request_id = message["id"]
        method = message["method"]
        handler = self._server_request_handler
        try:
            if handler is None:
                raise KeyError(method)
            result = handler(method, message.get("params") or {})
        except KeyError:
            reply = {
                "jsonrpc": _JSON_RPC,
                "id": request_id,
                "error": {"code": METHOD_NOT_FOUND, "message": method},
            }
        except Exception as exc:
            logger.exception("copilot ACP server request %s failed", method)
            reply = {
                "jsonrpc": _JSON_RPC,
                "id": request_id,
                "error": {"code": INTERNAL_ERROR, "message": str(exc)},
            }
        else:
            reply = {"jsonrpc": _JSON_RPC, "id": request_id, "result": result}
        try:
            self._write(reply)
        except HarnessProtocolError:
            logger.debug("copilot ACP exited before the reply to %s", method)

    def _fail_pending(self) -> None:
        with self._state_lock:
            self._alive = False
            waiting = list(self._pending.values())
            self._pending.clear()
        for pending in waiting:
            pending.resolve({}, f"process exited.{self._stderr_hint()}")

    def _stderr_hint(self) -> str:
        if self._stderr is None:
            return ""
        text = self._stderr.text()
        return f" stderr: {text}" if text else ""
