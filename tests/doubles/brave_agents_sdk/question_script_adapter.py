import sys
from typing import Any

from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_capabilities import HarnessCapabilities
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_status import HarnessStatus
from brave_agents_sdk.subprocess_harness_adapter import SubprocessHarnessAdapter

# The child reads a start line, asks one question, reads the answer, then reports it.
_CHILD_SCRIPT = """
import json, sys
sys.stdin.readline()
print(json.dumps({"type": "question", "text": "Proceed?"}), flush=True)
answer = json.loads(sys.stdin.readline())
print(json.dumps({"type": "done", "text": "answer=" + answer["text"]}), flush=True)
"""


class QuestionScriptAdapter(SubprocessHarnessAdapter):
    def __init__(self, resolver: CommandResolver) -> None:
        super().__init__(sys.executable, resolver)

    @property
    def name(self) -> str:
        return "script"

    @property
    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities()

    def build_argv(self, request: HarnessRequest) -> list[str]:
        return ["-c", _CHILD_SCRIPT]

    def start_messages(self, request: HarnessRequest) -> list[dict[str, Any]]:
        return [{"type": "start"}]

    def map_record(self, record: dict[str, Any]) -> HarnessEvent | None:
        if record.get("type") == "question":
            return HarnessEvent(kind=HarnessEventKind.QUESTION, text=record["text"], raw=record)
        return None

    def answer_message(self, record: dict[str, Any], answer: str) -> dict[str, Any] | None:
        return {"type": "answer", "text": answer}

    def terminal_outcome(self, record: dict[str, Any], text: str) -> HarnessOutcome | None:
        if record.get("type") == "done":
            return HarnessOutcome(status=HarnessStatus.COMPLETED, text=record["text"])
        return None
