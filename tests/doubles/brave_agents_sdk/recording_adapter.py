from brave_agents_sdk.harness_adapter import EventCallback
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_request import HarnessRequest


class RecordingAdapter:
    name = "fake"

    def __init__(self, outcome: HarnessOutcome, events: tuple[HarnessEvent, ...] = ()) -> None:
        self._outcome = outcome
        self._events = events
        self.last_request: HarnessRequest | None = None

    def invoke(self, request: HarnessRequest, cancel_signal, on_event: EventCallback) -> HarnessOutcome:
        self.last_request = request
        for event in self._events:
            on_event(event)
        return self._outcome
