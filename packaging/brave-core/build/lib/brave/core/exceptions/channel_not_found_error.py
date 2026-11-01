"""Raised when an unknown channel name is used on the Core Bus."""

from brave.core.exceptions.bus_error import BusError


class ChannelNotFoundError(BusError):
    """Raised when a channel does not exist on the bus."""
