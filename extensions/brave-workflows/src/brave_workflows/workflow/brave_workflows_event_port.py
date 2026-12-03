"""Durable event-broker port used by Serverless Workflow emit and listen tasks."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EventDelivery:
    """One broker delivery whose acknowledgement follows a durable checkpoint."""

    event: dict[str, Any]
    _acknowledge: Callable[[], None]
    _reject: Callable[[], None]

    def acknowledge(self) -> None:
        """Acknowledge the event after the workflow has checkpointed its progress."""
        self._acknowledge()

    def reject(self) -> None:
        """Reject or release the event when processing cannot be committed."""
        self._reject()


class WorkflowEventSubscription(ABC):
    """Independent ordered event stream for one workflow listener."""

    @abstractmethod
    def receive(self, timeout_seconds: float | None = None) -> EventDelivery | None:
        """Return the next delivery, or None when the receive timeout expires."""

    @abstractmethod
    def close(self) -> None:
        """Release subscription resources."""


class WorkflowEventPort(ABC):
    """Broker adapter for CloudEvent publication and durable subscriptions.

    Each subscription must receive its own ordered delivery stream. Adapters
    backed by durable brokers must not acknowledge a delivery until the
    executor calls EventDelivery.acknowledge after committing its checkpoint.
    """

    @abstractmethod
    def publish(self, event: dict[str, Any]) -> None:
        """Publish one CloudEvent envelope."""

    @abstractmethod
    def subscribe(self) -> WorkflowEventSubscription:
        """Create an independent subscription for one listen task."""
