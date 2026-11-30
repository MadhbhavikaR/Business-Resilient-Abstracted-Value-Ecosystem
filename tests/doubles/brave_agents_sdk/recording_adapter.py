from brave_agents_sdk.harness_adapter import EventCallback, QuestionCallback
from brave_agents_sdk.harness_capabilities import HarnessCapabilities
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_request import HarnessRequest


class RecordingAdapter:
    name = "fake"

    def __init__(
        self,
        outcome: HarnessOutcome,
        events: tuple[HarnessEvent, ...] = (),
        supports_mcp_servers: bool = False,
    ) -> None:
        self._outcome = outcome
        self._events = events
        self._supports_mcp_servers = supports_mcp_servers
        self.last_request: HarnessRequest | None = None
        self.last_on_question: QuestionCallback | None = None

    @property
    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(mcp_servers=self._supports_mcp_servers)

    def invoke(
        self,
        request: HarnessRequest,
        cancel_signal,
        on_event: EventCallback,
        on_question: QuestionCallback | None = None,
    ) -> HarnessOutcome:
        self.last_request = request
        self.last_on_question = on_question
        for event in self._events:
            on_event(event)
        return self._outcome
