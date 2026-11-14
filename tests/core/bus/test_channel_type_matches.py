"""Tests for Channel type pattern matching."""

from brave.core.bus.channel import Channel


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
