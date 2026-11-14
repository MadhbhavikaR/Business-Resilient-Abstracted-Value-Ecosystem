"""Tests for Core Bus channel creation and lookup."""

import pytest

from brave.core.bus import Bus
from brave.core.exceptions import ChannelNotFoundError


class TestChannelManagement:
    def test_create_channel_idempotent(self):
        bus = Bus()
        first = bus.create_channel("results")
        second = bus.create_channel("results")
        assert first is second
        assert bus.channel_names == ("results",)

    def test_get_channel_missing_raises(self):
        with pytest.raises(ChannelNotFoundError, match="missing"):
            Bus().get_channel("missing")

    def test_has_channel_and_creation_order(self):
        bus = Bus()
        bus.create_channel("a")
        bus.create_channel("b")
        assert bus.has_channel("a") and bus.has_channel("b")
        assert not bus.has_channel("c")
        assert bus.channel_names == ("a", "b")
