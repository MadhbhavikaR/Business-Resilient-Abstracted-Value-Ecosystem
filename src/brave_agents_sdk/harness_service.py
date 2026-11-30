"""Facade that runs one prompt through a harness adapter and returns a plain dict."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from brave_agents_sdk.cancel_signal import CancelSignal
from brave_agents_sdk.harness_adapter import HarnessAdapter, QuestionCallback
from brave_agents_sdk.harness_error import HarnessError
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_mcp_server import HarnessMcpServer, parse_mcp_servers
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.never_cancel_signal import NeverCancelSignal

EventSink = Callable[[dict[str, Any]], None]
QuestionSink = Callable[[dict[str, Any]], str]
SecretResolver = Callable[[str], str]


class HarnessService:
    """Expose one harness adapter as a plain service for the platform.

    Calls use only Python builtins for their results. A workflow or another
    extension can use the service without importing harness types.

    Attributes:
        name: Harness identifier, copied from the adapter.
    """

    def __init__(self, adapter: HarnessAdapter, secret_resolver: SecretResolver | None = None) -> None:
        """Wrap one adapter.

        Args:
            adapter: The harness adapter to run prompts through.
            secret_resolver: Returns the value for a secret reference such as ``auth:sar``.
                Needed only when a caller passes ``secret_refs`` in ``mcp_servers``.
        """
        self._adapter = adapter
        self._secret_resolver = secret_resolver

    @property
    def name(self) -> str:
        """Return the harness identifier."""
        return self._adapter.name

    def list_models(self) -> list[dict[str, str]]:
        """Return the model cards. Each card has ``id``, ``name``, ``description``, and ``usage``."""
        return [dict(card) for card in self._adapter.list_models()]

    def set_model(self, model: str) -> None:
        """Make ``model`` the default for later prompts. Raises HarnessError when unsupported."""
        self._adapter.set_model(model)

    def list_efforts(self) -> list[str]:
        """Return the reasoning effort levels the harness offers. Empty when it has none."""
        return list(self._adapter.list_efforts())

    def current_selection(self) -> dict[str, str]:
        """Return the ``model`` and ``effort`` in use. Empty strings when the harness has none."""
        return dict(self._adapter.current_selection())

    def set_effort(self, effort: str) -> None:
        """Make ``effort`` the reasoning effort for later prompts. Raises HarnessError when unsupported."""
        self._adapter.set_effort(effort)

    def invoke(
        self,
        prompt: str,
        timeout_seconds: float,
        model: str | None = None,
        working_directory: str | None = None,
        options: dict[str, Any] | None = None,
        on_event: EventSink | None = None,
        cancel_signal: CancelSignal | None = None,
        on_question: QuestionSink | None = None,
        mcp_servers: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Run one prompt and return its outcome.

        Args:
            prompt: Full prompt text.
            timeout_seconds: Wall-clock limit for the invocation.
            model: Model name, or None for the harness default.
            working_directory: Directory the harness runs in, or None.
            options: Harness-specific options. ``allow_all_tools: True`` lets the
                harness run its tools. Tools stay off otherwise.
            on_event: Receives ``{"kind": str, "text": str}`` for each event.
            cancel_signal: Stops the invocation when it reports True.
            on_question: Receives the ``{"kind": str, "text": str}`` question event
                and returns the answer text. Without it, a harness question fails
                the invocation.
            mcp_servers: MCP servers the harness starts for the run. Each entry has
                ``name``, ``command``, and optional ``args``, ``env``, and ``secret_refs``.
                The harness must support ``mcp_servers``; otherwise the call raises.

        Returns:
            A dict with ``status`` (completed, failed, cancelled, or
            timed_out), ``text``, and ``error_message``.

        Raises:
            HarnessError: When the harness does not support ``mcp_servers``, or a
                secret reference cannot be resolved.
            ValueError: When an ``mcp_servers`` entry is not valid.
        """
        servers = self._parse_servers(mcp_servers)
        request = HarnessRequest(
            prompt=prompt,
            timeout_seconds=timeout_seconds,
            model=model,
            working_directory=Path(working_directory) if working_directory else None,
            options=options,
            mcp_servers=servers,
        )
        outcome = self._adapter.invoke(
            request,
            cancel_signal or NeverCancelSignal(),
            _relay(on_event),
            _relay_question(on_question),
        )
        return {
            "status": outcome.status.value,
            "text": outcome.text,
            "error_message": outcome.error_message,
        }

    def _parse_servers(self, mcp_servers: list[dict[str, Any]] | None) -> tuple[HarnessMcpServer, ...]:
        """Check support, then convert and resolve the MCP server entries."""
        if not mcp_servers:
            return ()
        if not self._adapter.capabilities.mcp_servers:
            raise HarnessError(
                f"{self.name} does not support mcp_servers. "
                "fix: remove mcpServers from the step, or use a harness that supports mcp_servers."
            )
        return parse_mcp_servers(mcp_servers, self._resolve_secret)

    def _resolve_secret(self, reference: str) -> str:
        if self._secret_resolver is None:
            raise HarnessError(
                f"secret reference '{reference}' cannot be resolved. "
                "fix: enable the auth extension for the caller."
            )
        return self._secret_resolver(reference)


def _relay(on_event: EventSink | None) -> Callable[[HarnessEvent], None]:
    """Convert SDK events to plain dicts for the caller."""

    def deliver(event: HarnessEvent) -> None:
        if on_event is not None:
            on_event({"kind": event.kind.value, "text": event.text})

    return deliver


def _relay_question(on_question: QuestionSink | None) -> QuestionCallback | None:
    """Convert a question event to a dict and check that the caller returns text."""
    if on_question is None:
        return None

    def answer(event: HarnessEvent) -> str:
        reply = on_question({"kind": event.kind.value, "text": event.text, "choices": list(event.choices)})
        if not isinstance(reply, str):
            raise TypeError(
                f"on_question must return the answer as a str, got {type(reply).__name__}. "
                "fix: return the answer text."
            )
        return reply

    return answer
