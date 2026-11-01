"""Tests for the Core Bus channel registry."""

import pytest

from brave.core.bus import Bus
from brave.core.bus.output import Output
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


class TestPublishSubscribe:
    def test_publish_requires_existing_channel(self):
        bus = Bus()
        with pytest.raises(ChannelNotFoundError, match="nope"):
            bus.publish("nope", Output(type_name="t"))

    def test_subscribe_requires_existing_channel(self):
        bus = Bus()
        with pytest.raises(ChannelNotFoundError, match="ghost"):
            bus.subscribe("ghost")

    def test_end_to_end_round_trip(self):
        bus = Bus()
        bus.create_channel("results")
        sub_all = bus.subscribe("results")
        bus.publish("results", Output(type_name="lineage.graph", payload=[1, 2]))
        got = sub_all.receive()
        assert got is not None and got.payload == [1, 2]

    def test_typed_subscriptions_split_traffic(self):
        bus = Bus()
        bus.create_channel("results")
        lineage = bus.subscribe("results", "lineage.*")
        catalog = bus.subscribe("results", "catalog.*")
        bus.publish("results", Output(type_name="catalog.item", payload="c"))
        bus.publish("results", Output(type_name="lineage.graph", payload="g"))
        assert lineage.receive().payload == "g"
        assert catalog.receive().payload == "c"
