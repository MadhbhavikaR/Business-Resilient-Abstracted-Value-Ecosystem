"""Tests for the engine service registry."""

import pytest

from brave.engine import ServiceRegistry


def test_add_and_get_service():
    registry = ServiceRegistry()
    sentinel = object()
    registry.add("http.client", sentinel)
    assert registry.get("http.client") is sentinel
    assert "http.client" in registry
    assert len(registry) == 1


def test_duplicate_name_raises_value_error():
    registry = ServiceRegistry()
    registry.add("svc.a", object())
    with pytest.raises(ValueError, match="duplicate service name 'svc.a'"):
        registry.add("svc.a", object())


@pytest.mark.parametrize("name", ["", "   ", 123])
def test_invalid_name_raises_value_error(name):
    registry = ServiceRegistry()
    with pytest.raises(ValueError, match="non-empty strings"):
        registry.add(name, object())


def test_get_unknown_service_raises_key_error():
    registry = ServiceRegistry()
    assert "nope" not in registry
    with pytest.raises(KeyError, match="unknown service 'nope'"):
        registry.get("nope")


def test_names_preserve_registration_order():
    registry = ServiceRegistry()
    for name in ("b.svc", "a.svc"):
        registry.add(name, object())
    assert registry.names == ("b.svc", "a.svc")


def test_items_returns_name_service_pairs_in_registration_order():
    registry = ServiceRegistry()
    first = object()
    second = object()
    registry.add("b.svc", first)
    registry.add("a.svc", second)
    assert registry.items() == (("b.svc", first), ("a.svc", second))
