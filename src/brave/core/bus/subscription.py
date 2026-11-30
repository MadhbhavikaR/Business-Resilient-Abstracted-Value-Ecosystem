"""Typed views over bus channels."""

from __future__ import annotations

import logging

from brave.core.bus.channel import Channel
from brave_core_sdk.output import Output

log = logging.getLogger(__name__)


class Subscription:
    """A pull handle for outputs of one type family on a channel.

    Created through :meth:`Bus.subscribe`; consumers call :meth:`receive`
    until it returns ``None``.
    """

    def __init__(self, channel: Channel, type_name: str | None = None) -> None:
        self._channel = channel
        self._type_name = type_name

    @property
    def channel_name(self) -> str:
        """Name of the channel this subscription is bound to."""
        return self._channel.name

    @property
    def type_filter(self) -> str | None:
        """Type pattern this subscription receives (None matches all)."""
        return self._type_name

    def receive(self) -> Output | None:
        """Pop and return the next matching output, or ``None``."""
        output = self._channel.receive(self._type_name)
        if output is not None:
            log.debug("receive from '%s': type=%s", self._channel.name, output.type_name)
        return output

    def peek(self) -> Output | None:
        """Return the next matching output without removing it."""
        return self._channel.peek(self._type_name)
