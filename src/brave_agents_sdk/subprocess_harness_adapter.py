"""Template Method base for harnesses that run as a child process.

The base class owns the invocation flow: start, read, timeout, cancel, and
the terminal outcome. Subclasses supply the protocol hooks for one harness.
"""

from __future__ import annotations

import queue
import subprocess
import time
from abc import abstractmethod
from typing import Any

from brave_agents_sdk.cancel_signal import CancelSignal
from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_adapter import EventCallback, HarnessAdapter
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_process_session import HarnessProcessSession
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.harness_unavailable_error import HarnessUnavailableError
from brave_agents_sdk.record_pump import RECORD_END

_POLL_SECONDS = 0.1


class SubprocessHarnessAdapter(HarnessAdapter):
    """Runs one prompt in a child process and maps its records to portable events.

    Args:
        executable: Command name or path of the harness executable.
        resolver: Finds the executable on PATH.
        cancel_grace_seconds: Time the process gets to stop after a stop request.
    """

    def __init__(
        self,
        executable: str,
        resolver: CommandResolver,
        cancel_grace_seconds: float = 2.0,
    ) -> None:
        self._executable = executable
        self._resolver = resolver
        self._cancel_grace_seconds = cancel_grace_seconds

    @property
    def executable(self) -> str:
        """Return the command name or path this adapter starts."""
        return self._executable

    def invoke(
        self,
        request: HarnessRequest,
        cancel_signal: CancelSignal,
        on_event: EventCallback,
    ) -> HarnessOutcome:
        """Run one prompt in a child process. See HarnessAdapter.invoke."""
        resolved = self._resolver.resolve(self._executable)
        argv = [resolved, *self.build_argv(request)]
        try:
            process = subprocess.Popen(
                argv,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(request.working_directory) if request.working_directory else None,
            )
        except OSError as error:
            raise HarnessUnavailableError(f"cannot start {self._executable}: {error}") from error

        session = HarnessProcessSession(process, self._cancel_grace_seconds)
        try:
            return self._drive(session, request, cancel_signal, on_event)
        finally:
            session.close()

    def _drive(
        self,
        session: HarnessProcessSession,
        request: HarnessRequest,
        cancel_signal: CancelSignal,
        on_event: EventCallback,
    ) -> HarnessOutcome:
        session.send_all(self.start_messages(request))
        streamed: list[str] = []
        final_text: str | None = None
        deadline = time.monotonic() + request.timeout_seconds

        while True:
            if cancel_signal.is_cancelled:
                return session.stop(self.cancel_message(), HarnessStatus.CANCELLED, "cancelled by caller")
            if time.monotonic() >= deadline:
                return session.stop(self.cancel_message(), HarnessStatus.TIMED_OUT, "harness timed out")
            try:
                item = session.pump.next_item(timeout=_POLL_SECONDS)
            except queue.Empty:
                continue

            if item is RECORD_END:
                session.wait_for_exit()
                text = final_text if final_text is not None else "".join(streamed)
                return self.outcome_on_exit(session.returncode(), text, session.stderr_text())
            if isinstance(item, Exception):
                session.kill()
                raise item

            event = self.map_record(item)
            if event is not None:
                if event.kind is HarnessEventKind.TEXT_DELTA:
                    streamed.append(event.text)
                on_event(event)
            found = self.final_text(item)
            if found is not None:
                final_text = found
            text = final_text if final_text is not None else "".join(streamed)
            outcome = self.terminal_outcome(item, text)
            if outcome is not None:
                session.finish(graceful=outcome.status is HarnessStatus.COMPLETED)
                return outcome

    @abstractmethod
    def build_argv(self, request: HarnessRequest) -> list[str]:
        """Return the arguments that follow the executable path."""

    def start_messages(self, request: HarnessRequest) -> list[dict[str, Any]]:
        """Return JSON messages written to stdin before output is read."""
        return []

    def cancel_message(self) -> dict[str, Any] | None:
        """Return the JSON message that asks the process to stop, or None."""
        return None

    def map_record(self, record: dict[str, Any]) -> HarnessEvent | None:
        """Map one native record to a portable event, or return None to skip it."""
        return None

    def final_text(self, record: dict[str, Any]) -> str | None:
        """Return the final answer text that this record carries, or None."""
        return None

    def terminal_outcome(self, record: dict[str, Any], text: str) -> HarnessOutcome | None:
        """Return the outcome if this record ends the invocation, else None."""
        return None

    def outcome_on_exit(self, returncode: int, text: str, stderr_text: str) -> HarnessOutcome:
        """Return the outcome when stdout ends without a terminal record."""
        if returncode == 0:
            return HarnessOutcome(status=HarnessStatus.COMPLETED, text=text)
        message = f"harness exited with code {returncode}"
        if stderr_text:
            message = f"{message}: {stderr_text}"
        return HarnessOutcome(status=HarnessStatus.FAILED, error_message=message)
