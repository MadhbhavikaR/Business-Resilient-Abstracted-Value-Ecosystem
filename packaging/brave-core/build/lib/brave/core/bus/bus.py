"""Core-managed output bus."""

from __future__ import annotations

import logging


from brave.core.bus.channel import Channel
from brave.core.bus.output import Output
from brave.core.bus.subscription import Subscription
from brave.core.exceptions.channel_not_found_error import ChannelNotFoundError


log = logging.getLogger(__name__)


class Bus:
    """Registry of named channels that transports strongly typed outputs.

    Components publish :class:`Output` values to a channel and other
    components pull them through subscriptions, so producers and consumers
    never depend on each other directly.
    """

    def __init__(self) -> None:
        self._channels: dict[str, Channel] = {}

    def create_channel(self, name: str) -> Channel:
        """Create a channel, returning the existing one when already present."""
        channel = self._channels.get(name)
        if channel is None:
            channel = Channel(name)
            self._channels[name] = channel
        return channel

    def get_channel(self, name: str) -> Channel:
        """Return the named channel or raise :class:`ChannelNotFoundError`."""
        try:
            return self._channels[name]
        except KeyError:
            raise ChannelNotFoundError(f"channel '{name}' does not exist") from None

    def has_channel(self, name: str) -> bool:
        """True when a channel with this name exists on the bus."""
        return name in self._channels

    @property
    def channel_names(self) -> tuple[str, ...]:
        """Names of all channels in creation order."""
        return tuple(self._channels)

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
