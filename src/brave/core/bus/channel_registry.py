"""Channel registry lifecycle helper for core bus orchestration."""

from __future__ import annotations

from brave.core.bus.channel import Channel
from brave.core.exceptions.channel_not_found_error import ChannelNotFoundError


class ChannelRegistry:
    """Owns channel creation, lookup, and name enumeration."""

    def __init__(self) -> None:
        self._channels: dict[str, Channel] = {}

    def create_channel(self, name: str) -> Channel:
        channel = self._channels.get(name)
        if channel is None:
            channel = Channel(name)
            self._channels[name] = channel
        return channel

    def get_channel(self, name: str) -> Channel:
        try:
            return self._channels[name]
        except KeyError:
            raise ChannelNotFoundError(f"channel '{name}' does not exist") from None

    def has_channel(self, name: str) -> bool:
        return name in self._channels

    @property
    def channel_names(self) -> tuple[str, ...]:
        return tuple(self._channels)
