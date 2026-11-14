"""Adapter for the pi coding agent in RPC mode."""

from __future__ import annotations

from typing import Any

from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_capabilities import HarnessCapabilities
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.subprocess_harness_adapter import SubprocessHarnessAdapter

PI_HARNESS_NAME = "pi"
_PROMPT_ID = "prompt-1"


class PiRpcAdapter(SubprocessHarnessAdapter):
    """Runs prompts through ``pi --mode rpc`` with JSON lines on stdin and stdout.

    A prompt response only confirms that pi accepted the prompt. The run ends
    at the ``agent_settled`` record.

    Args:
        resolver: Finds the pi executable on PATH.
        executable: Command name or path of pi.
    """

    def __init__(self, resolver: CommandResolver, executable: str = "pi") -> None:
        super().__init__(executable, resolver)

    @property
    def name(self) -> str:
        """Return the harness identifier."""
        return PI_HARNESS_NAME

    @property
    def capabilities(self) -> HarnessCapabilities:
        """Return the pi feature flags."""
        return HarnessCapabilities(streaming=True, cancel=True)

    def build_argv(self, request: HarnessRequest) -> list[str]:
        """Start pi in RPC mode without a session file and without extensions."""
        argv = ["--mode", "rpc", "--no-session", "--no-extensions"]
        if request.model:
            argv += ["--model", request.model]
        return argv

    def start_messages(self, request: HarnessRequest) -> list[dict[str, Any]]:
        """Send one prompt command."""
        return [{"id": _PROMPT_ID, "type": "prompt", "message": request.prompt}]

    def cancel_message(self) -> dict[str, Any] | None:
        """Ask pi to abort the running agent."""
        return {"type": "abort"}

    def map_record(self, record: dict[str, Any]) -> HarnessEvent | None:
        """Map a text delta from a message update to a portable text event."""
        if record.get("type") != "message_update":
            return None
        update = record.get("assistantMessageEvent")
        if not isinstance(update, dict) or update.get("type") != "text_delta":
            return None
        return HarnessEvent(
            kind=HarnessEventKind.TEXT_DELTA,
            text=str(update.get("delta", "")),
            raw=record,
        )

    def terminal_outcome(self, record: dict[str, Any], text: str) -> HarnessOutcome | None:
        """Fail on a rejected prompt. Complete on ``agent_settled``."""
        if record.get("type") == "response" and record.get("command") == "prompt":
            if record.get("success") is False:
                reason = str(record.get("error", "pi rejected the prompt"))
                return HarnessOutcome(status=HarnessStatus.FAILED, error_message=reason)
            return None
        if record.get("type") == "agent_settled":
            return HarnessOutcome(status=HarnessStatus.COMPLETED, text=text)
        return None
