"""Named, ordered queues of outputs on the Core Bus."""

from __future__ import annotations

from brave.core.bus.output import Output


def type_matches(type_name: str, pattern: str | None) -> bool:
    """Return True when ``type_name`` satisfies a subscription pattern.

    A ``None`` pattern matches every output. An exact pattern matches the
    identical type name. A pattern ending in ``".*"`` matches any type
    under that family prefix (for example ``"lineage.*"``).
    """
    if pattern is None:
        return True
    if pattern.endswith(".*"):
        return type_name.startswith(pattern[:-1])
    return type_name == pattern


class Channel:
    """A named FIFO queue of outputs.

    Channels are created by the :class:`~brave.core.bus.bus.Bus`; consumers
    pull outputs through :meth:`receive` or inspect them with :meth:`peek`.
    """

    def __init__(self, name: str) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("channel name must be a non-empty string")
        self.name = name
        self._outputs: list[Output] = []

    def publish(self, output: Output) -> None:
        """Append an output to the tail of the channel."""
        if not isinstance(output, Output):
            raise TypeError(f"expected Output, got {type(output).__name__}")
        self._outputs.append(output)

    def receive(self, type_name: str | None = None) -> Output | None:
        """Pop and return the oldest matching output.

        ``type_name`` is a subscription pattern (None, exact, or family).
        Returns ``None`` when no stored output matches; non-matching outputs
        stay queued for other subscribers.
        """
        for index, candidate in enumerate(self._outputs):
            if type_matches(candidate.type_name, type_name):
                return self._outputs.pop(index)
        return None

    def peek(self, type_name: str | None = None) -> Output | None:
        """Return the oldest matching output without removing it."""
        for candidate in self._outputs:
            if type_matches(candidate.type_name, type_name):
                return candidate
        return None

    @property
    def size(self) -> int:
        """Number of outputs currently queued on this channel."""
        return len(self._outputs)

    @property
    def is_empty(self) -> bool:
        """True when no outputs are queued."""
        return not self._outputs
