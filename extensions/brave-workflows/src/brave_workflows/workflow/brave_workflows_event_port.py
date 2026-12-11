"""Durable event-broker port used by Serverless Workflow emit and listen tasks.

A broker adapter must provide stable delivery IDs and implement redelivery as
at-least-once. The workflow checkpoint records a delivery ID before ack; on
recovery the adapter can use the ID for deduplication/settlement and hosts can
inspect the persisted IDs to reconcile uncertain acknowledgements.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EventDelivery:
    """One broker delivery with a stable identity and explicit settlement."""

    event: dict[str, Any]
    _acknowledge: Callable[[], None]
    _reject: Callable[[], None]
    delivery_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.event, dict):
            raise TypeError("event delivery payload must be an object")
        if not isinstance(self.delivery_id, str) or not self.delivery_id:
            raise ValueError("event delivery ID must be a non-empty string")
        if not callable(self._acknowledge) or not callable(self._reject):
            raise TypeError("event delivery settlement callbacks must be callable")

    def acknowledge(self) -> None:
        """Acknowledge only after the corresponding checkpoint is durable."""
        self._acknowledge()

    def reject(self) -> None:
        """Release or negatively acknowledge an uncommitted delivery."""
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
    """Host adapter for CloudEvent publication and durable subscriptions.

    Each subscription must receive its own ordered delivery stream. Deliveries
    must carry stable, non-empty IDs unique within the broker's subscription
    scope. The adapter MUST be at-least-once: if a worker crashes after its
    checkpoint is committed but before ack is confirmed, the same delivery ID
    may be delivered again. The executor persists IDs with event progress and
    acknowledges only after the checkpoint store returns successfully.

    Adapters must make acknowledgement idempotent and retain enough broker
    state to redeliver unacknowledged deliveries after consumer restart. The
    engine cannot make a non-durable host broker durable on its own.
    """

    @abstractmethod
    def publish(self, event: dict[str, Any]) -> None:
        """Publish one CloudEvent envelope; repeated event IDs must be idempotent."""

    @abstractmethod
    def subscribe(self, subscription_id: str) -> WorkflowEventSubscription:
        """Open/resume a stable listener subscription for this run/task path."""
