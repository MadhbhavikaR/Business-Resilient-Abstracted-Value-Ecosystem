"""Core-managed output bus."""

from __future__ import annotations

import logging


from brave.core.bus.channel import Channel
from brave.core.bus.channel_registry import ChannelRegistry
from brave.core.bus.output import Output
from brave.core.bus.subscription import Subscription


log = logging.getLogger(__name__)


class Bus:
    """Registry of named channels that transports strongly typed outputs.

    Components publish :class:`Output` values to a channel and other
    components pull them through subscriptions, so producers and consumers
    never depend on each other directly.
    """

    def __init__(self) -> None:
        self._registry = ChannelRegistry()

    def create_channel(self, name: str) -> Channel:
        """Create a channel, returning the existing one when already present."""
        return self._registry.create_channel(name)

    def get_channel(self, name: str) -> Channel:
        """Return the named channel or raise :class:`ChannelNotFoundError`."""
        return self._registry.get_channel(name)

    def has_channel(self, name: str) -> bool:
        """True when a channel with this name exists on the bus."""
        return self._registry.has_channel(name)

    @property
    def channel_names(self) -> tuple[str, ...]:
        """Names of all channels in creation order."""
        return self._registry.channel_names

    def publish(self, name: str, output: Output) -> None:
        """Append an output to the named channel.

        The channel must already exist; publishing never creates channels
        implicitly so that unknown names surface immediately.
        """
        self.get_channel(name).publish(output)
        log.debug("publish to channel '%s': type=%s", name, output.type_name)

    def subscribe(self, name: str, type_name: str | None = None) -> Subscription:
        """Create a subscription on the named channel filtered by type."""
        return Subscription(self.get_channel(name), type_name)
