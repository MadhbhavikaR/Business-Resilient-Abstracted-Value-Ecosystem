"""Facade that runs one prompt through a harness adapter and returns a plain dict."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from brave_agents_sdk.cancel_signal import CancelSignal
from brave_agents_sdk.harness_adapter import HarnessAdapter
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.never_cancel_signal import NeverCancelSignal

EventSink = Callable[[dict[str, Any]], None]


class HarnessService:
    """Expose one harness adapter as a plain service for the platform.

    Calls use only Python builtins for their results. A workflow or another
    extension can use the service without importing harness types.

    Attributes:
        name: Harness identifier, copied from the adapter.
    """

    def __init__(self, adapter: HarnessAdapter) -> None:
        """Wrap one adapter.

        Args:
            adapter: The harness adapter to run prompts through.
        """
        self._adapter = adapter

    @property
    def name(self) -> str:
        """Return the harness identifier."""
        return self._adapter.name

    def invoke(
        self,
        prompt: str,
        timeout_seconds: float,
        model: str | None = None,
        output_schema: dict[str, Any] | None = None,
        working_directory: str | None = None,
        options: dict[str, Any] | None = None,
        on_event: EventSink | None = None,
        cancel_signal: CancelSignal | None = None,
    ) -> dict[str, Any]:
        """Run one prompt and return its outcome.

        Args:
            prompt: Full prompt text.
            timeout_seconds: Wall-clock limit for the invocation.
            model: Model name, or None for the harness default.
            output_schema: JSON Schema the answer must satisfy, or None.
            working_directory: Directory the harness runs in, or None.
            options: Harness-specific options.
            on_event: Receives ``{"kind": str, "text": str}`` for each event.
            cancel_signal: Stops the invocation when it reports True.

        Returns:
            A dict with ``status`` (completed, failed, cancelled, or
            timed_out), ``text``, and ``error_message``.
        """
        request = HarnessRequest(
            prompt=prompt,
            timeout_seconds=timeout_seconds,
            model=model,
            output_schema=output_schema,
            working_directory=Path(working_directory) if working_directory else None,
            options=options,
        )
        outcome = self._adapter.invoke(
            request,
            cancel_signal or NeverCancelSignal(),
            _relay(on_event),
        )
        return {
            "status": outcome.status.value,
            "text": outcome.text,
            "error_message": outcome.error_message,
        }


def _relay(on_event: EventSink | None) -> Callable[[HarnessEvent], None]:
    """Convert SDK events to plain dicts for the caller."""

    def deliver(event: HarnessEvent) -> None:
        if on_event is not None:
            on_event({"kind": event.kind.value, "text": event.text})

    return deliver
