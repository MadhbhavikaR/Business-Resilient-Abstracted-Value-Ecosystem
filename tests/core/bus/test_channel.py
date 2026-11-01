"""Tests for named output channels."""

import pytest

from brave.core.bus.channel import Channel
from brave.core.bus.output import Output


def _out(type_name="lineage.graph", payload=None):
    return Output(type_name=type_name, payload=payload)


class TestTypeMatches:
    def test_none_pattern_matches_all(self):
        assert Channel.type_matches("anything.here", None)

    def test_exact_match(self):
        assert Channel.type_matches("lineage.graph", "lineage.graph")
        assert not Channel.type_matches("lineage.edge", "lineage.graph")

    def test_family_prefix(self):
        assert Channel.type_matches("lineage.graph", "lineage.*")
        assert not Channel.type_matches("catalog.item", "lineage.*")

    def test_family_does_not_match_bare_name(self):
        assert not Channel.type_matches("lineage", "lineage.*")


class TestChannel:
    def test_requires_non_empty_name(self):
        with pytest.raises(ValueError, match="name"):
            Channel("")

    def test_publish_and_receive_fifo(self):
        channel = Channel("results")
        first = _out(payload=1)
        second = _out(payload=2)
        channel.publish(first)
        channel.publish(second)
        assert channel.receive() is first
        assert channel.receive() is second
        assert channel.receive() is None

    def test_receive_filters_by_type(self):
        channel = Channel("results")
        keep = _out("lineage.graph", payload="g")
        skip = _out("catalog.item", payload="c")
        channel.publish(keep)
        channel.publish(skip)
        assert channel.receive("lineage.*") is keep
        assert channel.size == 1
        assert channel.receive() is skip

    def test_peek_does_not_remove(self):
        channel = Channel("results")
        out = _out(payload="x")
        channel.publish(out)
        assert channel.peek() is out
        assert channel.size == 1

    def test_publish_rejects_non_output(self):
        with pytest.raises(TypeError, match="Output"):
            Channel("c").publish({"nope": 1})

    def test_size_and_is_empty(self):
        channel = Channel("results")
        assert channel.is_empty and channel.size == 0
        channel.publish(_out())
        assert not channel.is_empty and channel.size == 1
