"""Tests for the extension registry."""

import pytest

from brave.core.extensions import ExtensionManifest, ExtensionRegistry
from brave.core.exceptions import ExtensionNotFoundError


def _manifest(name: str, **kwargs) -> ExtensionManifest:
    return ExtensionManifest(name=name, **kwargs)


def test_register_and_get_preserve_order():
    registry = ExtensionRegistry()
    registry.register(_manifest("b"))
    registry.register(_manifest("a"))
    assert registry.names == ("b", "a")
    assert registry.get("a").name == "a"
    assert registry.has("a") and not registry.has("c")


def test_register_rejects_duplicates_and_non_manifests():
    registry = ExtensionRegistry()
    registry.register(_manifest("a"))
    with pytest.raises(ValueError, match="already registered"):
        registry.register(_manifest("a"))
    with pytest.raises(TypeError, match="ExtensionManifest"):
        registry.register("not a manifest")  # type: ignore[arg-type]


def test_get_unknown_raises():
    with pytest.raises(ExtensionNotFoundError, match="not registered"):
        ExtensionRegistry().get("ghost")


def test_with_capability_returns_providers_in_order():
    registry = ExtensionRegistry()
    registry.register(_manifest("one", capabilities=["search"]))
    registry.register(_manifest("two", capabilities=["other"]))
    registry.register(_manifest("three", capabilities=["search"]))
    providers = registry.with_capability("search")
    assert [m.name for m in providers] == ["one", "three"]
    assert registry.with_capability("missing") == ()


def test_missing_dependencies_reports_gaps_in_declaration_order():
    registry = ExtensionRegistry()
    registry.register(_manifest("a"))
    registry.register(_manifest("c"))
    registry.register(_manifest("b", dependencies=["c", "zz", "a", "yy"]))
    assert registry.missing_dependencies("b") == ("zz", "yy")
    assert registry.missing_dependencies("a") == ()


def test_missing_dependencies_unknown_name_raises():
    with pytest.raises(ExtensionNotFoundError, match="not registered"):
        ExtensionRegistry().missing_dependencies("ghost")


def test_remove_returns_true_when_manifest_existed():
    registry = ExtensionRegistry()
    registry.register(_manifest("alpha"))
    assert registry.remove("alpha") is True
    assert registry.names == ()
    with pytest.raises(ExtensionNotFoundError, match="not registered"):
        registry.get("alpha")


def test_remove_returns_false_when_manifest_missing():
    registry = ExtensionRegistry()
    assert registry.remove("missing") is False
