"""Owns one harness child process, its pipes, and its shutdown sequence."""

from __future__ import annotations

import json
import subprocess
from typing import Any

from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.record_pump import RecordPump
from brave_agents_sdk.stderr_tail import StderrTail


class HarnessProcessSession:
    """Writes JSON to stdin, reads records from stdout, and stops the process.

    Args:
        process: A started child process with piped stdin, stdout, and stderr.
        cancel_grace_seconds: Time the process gets to exit after a stop request.
    """

    def __init__(self, process: subprocess.Popen[bytes], cancel_grace_seconds: float) -> None:
        self._process = process
        self._grace = cancel_grace_seconds
        self.pump = RecordPump(process.stdout)  # type: ignore[arg-type]
        self._stderr = StderrTail(process.stderr)  # type: ignore[arg-type]
        self.pump.start()
        self._stderr.start()

    def send_all(self, messages: list[dict[str, Any]]) -> None:
        """Write messages to stdin. Close stdin when there are none."""
        if not messages:
            self._close_stdin()
            return
        for message in messages:
            self._write(message)

    def send_text(self, text: str) -> None:
        """Write raw text to stdin, then close stdin so the process reads to end of input."""
        stdin = self._process.stdin
        if stdin is None or stdin.closed:
            return
        try:
            stdin.write(text.encode("utf-8"))
            stdin.flush()
        except BrokenPipeError:
            # The process already exited. Its exit code and stderr explain why.
            pass
        self._close_stdin()

    def stop(
        self,
        cancel_message: dict[str, Any] | None,
        status: HarnessStatus,
        reason: str,
    ) -> HarnessOutcome:
        """Ask the process to stop, wait for the grace period, then kill it."""
        if cancel_message is not None:
            self._write(cancel_message)
        self._close_stdin()
        try:
            self._process.wait(timeout=self._grace)
        except subprocess.TimeoutExpired:
            self.kill()
        return HarnessOutcome(status=status, error_message=reason)

    def finish(self, graceful: bool) -> None:
        """Close stdin after a terminal record.

        Args:
            graceful: True to give the process the grace period to exit.
                False to kill it at once.
        """
        self._close_stdin()
        try:
            self._process.wait(timeout=self._grace if graceful else 0)
        except subprocess.TimeoutExpired:
            self.kill()

    def wait_for_exit(self) -> None:
        """Wait for the process to exit after its stdout ended."""
        self._process.wait()

    def returncode(self) -> int:
        """Return the exit code of the process."""
        return int(self._process.returncode)

    def stderr_text(self) -> str:
        """Return the kept stderr lines."""
        return self._stderr.text()

    def kill(self) -> None:
        """Kill the process if it still runs."""
        if self._process.poll() is None:
            self._process.kill()
            self._process.wait()

    def close(self) -> None:
        """Release stdin and kill any process that still runs."""
        self._close_stdin()
        self.kill()

    def _write(self, message: dict[str, Any]) -> None:
        stdin = self._process.stdin
        if stdin is None or stdin.closed:
            return
        payload = json.dumps(message, separators=(",", ":")) + "\n"
        try:
            stdin.write(payload.encode("utf-8"))
            stdin.flush()
        except BrokenPipeError:
            # The process already exited. Its exit code and stderr explain why.
            self._close_stdin()

    def _close_stdin(self) -> None:
        stdin = self._process.stdin
        if stdin is not None and not stdin.closed:
            try:
                stdin.close()
            except BrokenPipeError:
                pass
