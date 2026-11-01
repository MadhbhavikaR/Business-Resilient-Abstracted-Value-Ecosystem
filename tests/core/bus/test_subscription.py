"""Tests for typed subscriptions over channels."""

from brave.core.bus.channel import Channel
from brave.core.bus.output import Output
from brave.core.bus.subscription import Subscription


def _channel_with_outputs():
    channel = Channel("results")
    graph = Output(type_name="lineage.graph", payload={"n": 1})
    item = Output(type_name="catalog.item", payload={"i": 2})
    channel.publish(graph)
    channel.publish(item)
    return channel, graph, item


class TestSubscription:
    def test_binds_channel_and_filter(self):
        channel, _, _ = _channel_with_outputs()
        sub = Subscription(channel, "lineage.*")
        assert sub.channel_name == "results"
        assert sub.type_filter == "lineage.*"

    def test_receive_pops_matching_only(self):
        channel, graph, item = _channel_with_outputs()
        sub = Subscription(channel, "lineage.*")
        assert sub.receive() is graph
        assert sub.receive() is None
        # the non-matching output is still queued for other subscribers
        assert channel.receive() is item

    def test_unfiltered_subscription_receives_all_in_order(self):
        channel, graph, item = _channel_with_outputs()
        sub = Subscription(channel)
        assert sub.type_filter is None
        assert sub.receive() is graph
        assert sub.receive() is item
        assert sub.receive() is None

    def test_peek_does_not_remove(self):
        channel, graph, _ = _channel_with_outputs()
        sub = Subscription(channel, "lineage.*")
        assert sub.peek() is graph
        assert sub.peek() is graph
