"""Tests for extension source installer bridge delegation."""

from __future__ import annotations

from pathlib import Path

from brave_tui.tui_runtime_pkg.brave_tui_extension_source_installer import ExtensionSourceInstaller
from doubles.extensions.brave_tui.stub_core_bridge import _StubCoreBridge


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


def test_local_source_keeps_relative_import_paths_resolvable(tmp_path) -> None:
    examples = tmp_path / "examples"
    source = examples / "extensions"
    _write_extension(source / "demo", name="demo")
    (source / "demo" / "extension.yaml").write_text(
        "name: demo\nversion: 1.0.0\nentry_point: demo_ext:Demo\nimport_paths:\n  - ../../shared/src\n",
        encoding="utf-8",
    )
    shared_src = examples / "shared" / "src"
    shared_src.mkdir(parents=True)
    installer = ExtensionSourceInstaller(tmp_path / "managed", core_bridge=_StubCoreBridge())

    installed = installer.install(f"local:{source}")

    installed_root = Path(installed.removeprefix("local:"))
    assert installed_root.is_symlink()
    manifest_dir = (installed_root / "demo").resolve()
    assert (manifest_dir / "../../shared/src").resolve() == shared_src.resolve()

    installed_again = installer.install(f"local:{source}")
    assert installed_again == installed


def test_local_source_does_not_use_registry_validation(tmp_path) -> None:
    bridge = _StubCoreBridge()
    source = tmp_path / "demo_extension"
    _write_extension(source, name="demo")
    installer = ExtensionSourceInstaller(tmp_path / "managed", core_bridge=bridge)

    installed = installer.install(f"local:{source}")

    assert installed.startswith("local:")
    assert bridge.registry_sources == []
