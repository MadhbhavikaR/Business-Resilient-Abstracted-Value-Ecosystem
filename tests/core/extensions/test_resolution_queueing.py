"""Focused tests for dependency queueing helper in resolution service."""

from __future__ import annotations

from brave.core.extensions.dependency import ExtensionDependency
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.registry import ExtensionRegistry
from brave.core.extensions.resolution import ExtensionSourceResolutionService


def _manifest(name: str, version: str) -> ExtensionManifest:
    return ExtensionManifest(
        name=name,
        version=version,
        entry_point=f"{name}_ext:{name.title()}Extension",
    )


def test_queue_dependency_source_skips_already_resolved_version() -> None:
    manifests = {"brave-auth": _manifest("brave-auth", "1.0.0")}
    pending: list[tuple[str, object, str | None, str | None]] = []

    ExtensionSourceResolutionService.queue_dependency_source(
        manifests=manifests,
        pending=pending,
        source="pypi:brave-extension-brave-auth==1.0.0",
        base_dir=None,
        dependency_name="brave-auth",
        dependency_version="1.0.0",
    )

    assert pending == []


def test_queue_dependency_source_enqueues_unresolved_dependency() -> None:
    manifests: dict[str, ExtensionManifest] = {}
    pending: list[tuple[str, object, str | None, str | None]] = []

    ExtensionSourceResolutionService.queue_dependency_source(
        manifests=manifests,
        pending=pending,
        source="local:extensions/brave-auth",
        base_dir=None,
        dependency_name="brave-auth",
        dependency_version="1.0.0",
    )

    assert pending == [("local:extensions/brave-auth", None, "brave-auth", "1.0.0")]


def test_is_already_resolved_true_for_matching_version() -> None:
    manifests = {"brave-http-client": _manifest("brave-http-client", "1.0")}

    assert ExtensionSourceResolutionService._is_already_resolved(manifests, "brave-http-client", "1.0")


def test_is_already_resolved_false_for_version_mismatch() -> None:
    manifests = {"brave-http-client": _manifest("brave-http-client", "2.0")}

    assert not ExtensionSourceResolutionService._is_already_resolved(manifests, "brave-http-client", "1.0")


def test_is_already_resolved_false_without_expected_name() -> None:
    manifests = {"brave-http-client": _manifest("brave-http-client", "1.0")}

    assert not ExtensionSourceResolutionService._is_already_resolved(manifests, None, None)


def test_pypi_source_with_installed_exact_version_skips_pip(tmp_path, monkeypatch) -> None:
    manifest_path = tmp_path / "extension.yaml"
    manifest_path.write_text(
        'name: brave-http-client\nversion: "0.1.0"\nentry_point: brave_http_client_ext:HttpClientExtension\n',
        encoding="utf-8",
    )
    installs: list[str] = []
    monkeypatch.setattr(
        ExtensionSourceResolutionService,
        "distribution_versions",
        classmethod(lambda cls: {"brave-extension-brave-http-client": "0.1.0"}),
    )
    monkeypatch.setattr(
        ExtensionSourceResolutionService,
        "pip_install",
        classmethod(lambda cls, target: installs.append(target)),
    )
    monkeypatch.setattr(
        ExtensionSourceResolutionService,
        "manifests_from_distribution",
        classmethod(
            lambda cls, dist_name: [manifest_path] if dist_name == "brave-extension-brave-http-client" else []
        ),
    )

    paths = ExtensionSourceResolutionService.resolve_source_paths(
        source_ref="pypi:brave-extension-brave-http-client",
        base_dir=None,
        expected_name="brave-http-client",
        expected_version="0.1.0",
    )

    assert installs == []
    assert paths == [manifest_path.resolve()]


def test_validate_registry_dependencies_accepts_dependency_known_to_live_registry() -> None:
    dependent = ExtensionManifest(
        name="brave-terminal",
        version="0.1.0",
        entry_point="brave_terminal_ext:TerminalExtension",
        dependencies=("brave_tui",),
        dependency_specs=(ExtensionDependency(name="brave_tui", version="0.1.0"),),
    )
    registry = ExtensionRegistry()
    registry.register(dependent)
    known = ExtensionRegistry()
    known.register(_manifest("brave_tui", "0.1.0"))

    ExtensionSourceResolutionService.validate_registry_dependencies(registry, known)


def test_validate_registry_dependencies_rejects_missing_dependency_without_known() -> None:
    import pytest

    from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError

    dependent = ExtensionManifest(
        name="brave-terminal",
        version="0.1.0",
        entry_point="brave_terminal_ext:TerminalExtension",
        dependencies=("brave_tui",),
        dependency_specs=(ExtensionDependency(name="brave_tui", version="0.1.0"),),
    )
    registry = ExtensionRegistry()
    registry.register(dependent)

    with pytest.raises(ExtensionNotFoundError, match="brave_tui==0.1.0"):
        ExtensionSourceResolutionService.validate_registry_dependencies(registry)


def test_resolve_plain_local_missing_path_raises_invalid_manifest_with_fix() -> None:
    import pytest

    from brave.core.exceptions.invalid_manifest_error import InvalidManifestError

    with pytest.raises(InvalidManifestError, match="fix: pass an existing folder"):
        ExtensionSourceResolutionService.resolve_plain_local("does/not/exist", None)
