"""Port that every harness adapter implements."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from brave_agents_sdk.cancel_signal import CancelSignal
from brave_agents_sdk.harness_capabilities import HarnessCapabilities
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_request import HarnessRequest

EventCallback = Callable[[HarnessEvent], None]


class HarnessAdapter(ABC):
    """Portable contract between BRAVE and one AI harness.

    Callers depend only on this class. Each harness add-on supplies one
    implementation.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the stable identifier of the harness, such as ``pi``."""

    @property
    @abstractmethod
    def capabilities(self) -> HarnessCapabilities:
        """Return the features this harness supports."""

    @abstractmethod
    def invoke(
        self,
        request: HarnessRequest,
        cancel_signal: CancelSignal,
        on_event: EventCallback,
    ) -> HarnessOutcome:
        """Run one prompt and return its final outcome.

        Args:
            request: The prompt and its limits.
            cancel_signal: Reports True when the caller asks to stop.
            on_event: Called for each streamed event, in order.

        Returns:
            The terminal outcome. Never raises for a prompt that fails.

        Raises:
            HarnessUnavailableError: If the harness cannot start.
            HarnessProtocolError: If the harness sends an invalid record.
        """
