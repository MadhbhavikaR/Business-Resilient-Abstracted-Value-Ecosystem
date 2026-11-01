"""Focused tests for dependency queueing helper in resolution service."""

from __future__ import annotations

from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.resolution import ExtensionSourceResolutionService


def _manifest(name: str, version: str) -> ExtensionManifest:
    return ExtensionManifest(
        name=name,
        version=version,
        entry_point=f"{name}_ext:{name.title()}Extension",
    )


def test_queue_dependency_source_skips_already_resolved_version() -> None:
    manifests = {"auth": _manifest("auth", "1.0.0")}
    pending: list[tuple[str, object, str | None, str | None]] = []

    ExtensionSourceResolutionService.queue_dependency_source(
        manifests=manifests,
        pending=pending,
        source="pypi:brave-extension-auth==1.0.0",
        base_dir=None,
        dependency_name="auth",
        dependency_version="1.0.0",
    )

    assert pending == []


def test_queue_dependency_source_enqueues_unresolved_dependency() -> None:
    manifests: dict[str, ExtensionManifest] = {}
    pending: list[tuple[str, object, str | None, str | None]] = []

    ExtensionSourceResolutionService.queue_dependency_source(
        manifests=manifests,
        pending=pending,
        source="local:extensions/auth",
        base_dir=None,
        dependency_name="auth",
        dependency_version="1.0.0",
    )

    assert pending == [("local:extensions/auth", None, "auth", "1.0.0")]
