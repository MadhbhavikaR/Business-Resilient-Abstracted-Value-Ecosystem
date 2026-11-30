"""Public boundary contract regressions for TUI runtime integration."""

from brave.core.extensions import ExtensionManifest, ExtensionRegistry
from brave.engine import ServiceRegistry


def test_public_registry_remove_and_service_items_contracts():
    registry = ExtensionRegistry()
    registry.register(
        ExtensionManifest(
            name="demo",
            description="demo",
            version="1.0.0",
            entry_point="demo_ext:DemoExtension",
        )
    )
    assert registry.remove("demo") is True
    assert registry.has("demo") is False

    services = ServiceRegistry()
    marker = object()
    services.add("demo.service", marker)
    assert services.items() == (("demo.service", marker),)
