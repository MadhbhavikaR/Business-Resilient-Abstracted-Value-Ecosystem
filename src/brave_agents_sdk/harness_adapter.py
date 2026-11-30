"""Port that every harness adapter implements."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from brave_agents_sdk.cancel_signal import CancelSignal
from brave_agents_sdk.harness_capabilities import HarnessCapabilities
from brave_agents_sdk.harness_error import HarnessError
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_request import HarnessRequest

EventCallback = Callable[[HarnessEvent], None]
QuestionCallback = Callable[[HarnessEvent], str]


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
        on_question: QuestionCallback | None = None,
    ) -> HarnessOutcome:
        """Run one prompt and return its final outcome.

        Args:
            request: The prompt and its limits.
            cancel_signal: Reports True when the caller asks to stop.
            on_event: Called for each streamed event, in order.
            on_question: Called with each QUESTION event. Returns the answer text.
                None when the caller cannot answer questions.

        Returns:
            The terminal outcome. Never raises for a prompt that fails.

        Raises:
            HarnessUnavailableError: If the harness cannot start.
            HarnessProtocolError: If the harness sends an invalid record.
        """

    def list_models(self) -> tuple[dict[str, str], ...]:
        """Return the models the harness offers, as cards. Empty when it has no model list.

        Each card has ``id``, ``name``, ``description``, and ``usage``. Use an empty
        string for a field the harness does not give.
        """
        return ()

    def set_model(self, model: str) -> None:
        """Make ``model`` the default for later prompts.

        Raises:
            HarnessError: When the harness does not support model selection.
        """
        raise HarnessError(
            f"{self.name} does not support model selection. fix: remove the model setting for {self.name}."
        )

    def list_efforts(self) -> tuple[str, ...]:
        """Return the reasoning effort levels the harness offers. Empty when it has none."""
        return ()

    def current_selection(self) -> dict[str, str]:
        """Return the model and reasoning effort in use, with ``model`` and ``effort`` keys.

        Use an empty string for a value the harness does not have.
        """
        return {"model": "", "effort": ""}

    def set_effort(self, effort: str) -> None:
        """Make ``effort`` the reasoning effort for later prompts.

        Raises:
            HarnessError: When the harness does not support reasoning effort.
        """
        raise HarnessError(
            f"{self.name} does not support reasoning effort. fix: remove the effort setting for {self.name}."
        )
