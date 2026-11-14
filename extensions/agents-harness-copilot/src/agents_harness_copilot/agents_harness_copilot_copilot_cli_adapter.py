"""Adapter for the GitHub Copilot CLI in non-interactive JSON mode."""

from __future__ import annotations

from typing import Any

from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_capabilities import HarnessCapabilities
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.subprocess_harness_adapter import SubprocessHarnessAdapter

COPILOT_HARNESS_NAME = "copilot"
_ALLOW_ALL_TOOLS_OPTION = "allow_all_tools"


class CopilotCliAdapter(SubprocessHarnessAdapter):
    """Runs one prompt with ``copilot -p`` and reads its JSON lines.

    The record shapes are not yet verified against a live Copilot CLI run.
    The mapping follows the flags in the CLI help. Stop is a process kill.

    Args:
        resolver: Finds the copilot executable on PATH.
        executable: Command name or path of the Copilot CLI.
    """

    def __init__(self, resolver: CommandResolver, executable: str = "copilot") -> None:
        super().__init__(executable, resolver)

    @property
    def name(self) -> str:
        """Return the harness identifier."""
        return COPILOT_HARNESS_NAME

    @property
    def capabilities(self) -> HarnessCapabilities:
        """Return the Copilot feature flags."""
        return HarnessCapabilities(streaming=True)

    def build_argv(self, request: HarnessRequest) -> list[str]:
        """Build a non-interactive prompt that returns JSON lines."""
        argv = ["-p", request.prompt, "--output-format", "json", "-s", "--no-ask-user"]
        if request.model:
            argv += ["--model", request.model]
        options = request.options or {}
        if options.get(_ALLOW_ALL_TOOLS_OPTION) is True:
            argv.append("--allow-all-tools")
        return argv

    def map_record(self, record: dict[str, Any]) -> HarnessEvent | None:
        """Map a message delta to a portable text event."""
        if record.get("type") != "assistant.message_delta":
            return None
        data = record.get("data")
        if not isinstance(data, dict):
            return None
        return HarnessEvent(
            kind=HarnessEventKind.TEXT_DELTA,
            text=str(data.get("deltaContent", "")),
            raw=record,
        )

    def final_text(self, record: dict[str, Any]) -> str | None:
        """Return the content of a complete assistant message."""
        if record.get("type") != "assistant.message":
            return None
        data = record.get("data")
        if not isinstance(data, dict) or "content" not in data:
            return None
        return str(data["content"])
