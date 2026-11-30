"""Capability double that returns scripted harness outcomes in order."""

from collections.abc import Callable, Sequence
from typing import Any

from brave_workflows.workflow.brave_workflows_capability_port import CapabilityPort


def outcome(status: str, text: str = "", error_message: str = "") -> dict[str, Any]:
    """Build one harness result dict, as an add-on returns it."""
    return {"status": status, "text": text, "error_message": error_message}


class ScriptedHarnessPort(CapabilityPort):
    """Serve ``agents.invoke.<name>:invoke`` from a list of scripted results."""

    def __init__(self, name: str, outcomes: Sequence[dict[str, Any]]) -> None:
        self._capability = f"agents.invoke.{name}:invoke"
        self._outcomes = list(outcomes)
        self.requests: list[dict[str, Any]] = []
        self._on_invoke: Callable[[], None] | None = None

    def before_next_invoke(self, action: Callable[[], None]) -> None:
        """Run an action at the start of the next invocation."""
        self._on_invoke = action

    def invoke(self, capability: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if capability != self._capability:
            raise AssertionError(f"unexpected capability {capability}")
        self.requests.append(arguments)
        if self._on_invoke is not None:
            self._on_invoke()
            self._on_invoke = None
        if not self._outcomes:
            raise AssertionError("ScriptedHarnessPort ran out of outcomes")
        return self._outcomes.pop(0)
