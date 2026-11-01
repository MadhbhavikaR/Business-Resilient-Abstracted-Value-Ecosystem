"""Tests for extension source installer bridge delegation."""

from __future__ import annotations

from pathlib import Path

from tui_runtime_pkg.extension_source_installer import ExtensionSourceInstaller


class _StubCoreBridge:
    def __init__(self) -> None:
        self.registry_sources: list[str] = []

    def validate_registry_source(self, source: str) -> None:
        self.registry_sources.append(source)


def _write_extension(root: Path, name: str = "sample") -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "extension.yaml").write_text(
        "\n".join(
            [
                f"name: {name}",
                "version: 1.0.0",
                "entry_point: sample_ext:SampleExtension",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def test_pypi_source_delegates_registry_validation(tmp_path) -> None:
    bridge = _StubCoreBridge()
    installer = ExtensionSourceInstaller(tmp_path / "managed", core_bridge=bridge)

    installed = installer.install("pypi:brave-extension-auth")

    assert installed == "pypi:brave-extension-auth"
    assert bridge.registry_sources == ["pypi:brave-extension-auth"]


def test_local_source_does_not_use_registry_validation(tmp_path) -> None:
    bridge = _StubCoreBridge()
    source = tmp_path / "demo_extension"
    _write_extension(source, name="demo")
    installer = ExtensionSourceInstaller(tmp_path / "managed", core_bridge=bridge)

    installed = installer.install(f"local:{source}")

    assert installed.startswith("local:")
    assert bridge.registry_sources == []
