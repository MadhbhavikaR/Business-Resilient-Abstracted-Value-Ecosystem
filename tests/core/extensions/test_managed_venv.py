"""Tests for the managed extension venv that holds extension dependencies."""

from __future__ import annotations

import json
import subprocess
import sys
import zipfile

import pytest

from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.managed_venv import ManagedExtensionVenv
from brave.core.extensions.manifest import ExtensionManifest


def _site_packages(root):
    site = root / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
    site.mkdir(parents=True)
    return site


def _make_venv(root):
    (root / "bin").mkdir(parents=True)
    (root / "bin" / "python").write_text("")
    return _site_packages(root)


def _manifest(tmp_path, dependencies: list[str]):
    ext_dir = tmp_path / "ext"
    ext_dir.mkdir(exist_ok=True)
    deps = ", ".join(json.dumps(item) for item in dependencies)
    (ext_dir / "pyproject.toml").write_text(
        f'[project]\nname = "demo"\nversion = "0.1.0"\ndependencies = [{deps}]\n',
        encoding="utf-8",
    )
    return ExtensionManifest(
        name="demo",
        entry_point="demo_ext:Demo",
        source_path=ext_dir / "extension.yaml",
    )


@pytest.fixture
def sys_path_restored(monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))


@pytest.fixture
def recorded_runs(monkeypatch):
    calls: list[list[str]] = []
    results: list[subprocess.CompletedProcess[str]] = []

    def fake_run(command):
        calls.append(list(command))
        if results:
            return results.pop(0)
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(ManagedExtensionVenv, "_run", staticmethod(fake_run))
    return calls, results


def test_install_wheel_uses_uv_without_deps_and_installs_missing_third_party(
    tmp_path, sys_path_restored, recorded_runs
):
    _make_venv(tmp_path / "venv")
    wheel = tmp_path / "demo-1.0.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr(
            "demo-1.0.0.dist-info/METADATA",
            "Name: demo\nRequires-Dist: brave-core-sdk>=0.1\nRequires-Dist: brave-test-missing-dep-xyz>=1\n",
        )
    calls, _ = recorded_runs

    ManagedExtensionVenv(root=tmp_path / "venv").install_wheel("demo", wheel)

    assert calls[0][:4] == ["uv", "--system-certs", "pip", "install"]
    assert "--no-deps" in calls[0]
    assert calls[0][-1] == str(wheel)
    assert calls[1][-1] == "brave-test-missing-dep-xyz>=1"
    assert len(calls) == 2


def test_activate_appends_site_packages_once(tmp_path, sys_path_restored):
    site = _make_venv(tmp_path / "venv")
    venv = ManagedExtensionVenv(root=tmp_path / "venv")

    venv.activate()
    venv.activate()

    assert sys.path.count(str(site)) == 1
    assert sys.path[-1] == str(site)


def test_activate_is_noop_without_venv(tmp_path, sys_path_restored):
    before = list(sys.path)
    ManagedExtensionVenv(root=tmp_path / "missing").activate()
    assert sys.path == before


def test_installs_only_missing_requirements(tmp_path, sys_path_restored, recorded_runs):
    calls, _ = recorded_runs
    root = tmp_path / "venv"
    _make_venv(root)
    manifest = _manifest(
        tmp_path,
        [
            "pytest>=1",
            "brave-core-sdk>=0.1,<0.2",
            "brave-test-absent-dependency==1.0",
        ],
    )

    ManagedExtensionVenv(root=root).ensure_manifest_dependencies(manifest)

    assert calls == [
        [str(root / "bin" / "python"), "-m", "pip", "install", "brave-test-absent-dependency==1.0"]
    ]


def test_skips_install_when_everything_is_satisfied(tmp_path, sys_path_restored, recorded_runs):
    calls, _ = recorded_runs
    root = tmp_path / "venv"
    _make_venv(root)
    manifest = _manifest(tmp_path, ["pytest>=1", "brave-core>=0.1"])

    ManagedExtensionVenv(root=root).ensure_manifest_dependencies(manifest)

    assert calls == []


def test_skips_requirements_with_false_marker(tmp_path, sys_path_restored, recorded_runs):
    calls, _ = recorded_runs
    root = tmp_path / "venv"
    _make_venv(root)
    manifest = _manifest(tmp_path, ['brave-test-absent-dependency==1.0; sys_platform == "no-such-os"'])

    ManagedExtensionVenv(root=root).ensure_manifest_dependencies(manifest)

    assert calls == []


def test_creates_venv_when_python_is_missing(tmp_path, sys_path_restored, monkeypatch):
    calls: list[list[str]] = []
    root = tmp_path / "venv"
    manifest = _manifest(tmp_path, ["brave-test-absent-dependency==1.0"])

    def fake_run(command):
        calls.append(list(command))
        if command[1:3] == ["-m", "venv"]:
            _make_venv(root)
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(ManagedExtensionVenv, "_run", staticmethod(fake_run))

    ManagedExtensionVenv(root=root).ensure_manifest_dependencies(manifest)

    assert calls[0] == [sys.executable, "-m", "venv", str(root)]
    assert calls[1][1:4] == ["-m", "pip", "install"]


def test_pip_failure_raises_runtime_error(tmp_path, sys_path_restored, recorded_runs):
    calls, results = recorded_runs
    root = tmp_path / "venv"
    _make_venv(root)
    results.append(subprocess.CompletedProcess([], 1, stdout="", stderr="no matching distribution"))
    manifest = _manifest(tmp_path, ["brave-test-absent-dependency==1.0"])

    with pytest.raises(RuntimeError, match="no matching distribution"):
        ManagedExtensionVenv(root=root).ensure_manifest_dependencies(manifest)


def test_pip_missing_falls_back_to_uv(tmp_path, sys_path_restored, recorded_runs):
    calls, results = recorded_runs
    root = tmp_path / "venv"
    _make_venv(root)
    results.append(subprocess.CompletedProcess([], 1, stdout="", stderr="No module named pip"))
    manifest = _manifest(tmp_path, ["brave-test-absent-dependency==1.0"])

    ManagedExtensionVenv(root=root).ensure_manifest_dependencies(manifest)

    assert calls[1][:3] == ["uv", "--system-certs", "pip"]
    assert "--python" in calls[1]


def test_manifest_without_pyproject_is_noop(tmp_path, sys_path_restored, recorded_runs):
    calls, _ = recorded_runs
    manifest = ExtensionManifest(
        name="bare",
        entry_point="bare_ext:Bare",
        source_path=tmp_path / "extension.yaml",
    )

    ManagedExtensionVenv(root=tmp_path / "venv").ensure_manifest_dependencies(manifest)

    assert calls == []


def test_invalid_pyproject_maps_to_invalid_manifest_error(tmp_path, sys_path_restored, recorded_runs):
    ext_dir = tmp_path / "ext"
    ext_dir.mkdir()
    (ext_dir / "pyproject.toml").write_text('[project]\ndependencies = ["not a valid req !!"]\n')
    manifest = ExtensionManifest(
        name="broken",
        entry_point="broken_ext:Broken",
        source_path=ext_dir / "extension.yaml",
    )

    with pytest.raises(InvalidManifestError):
        ManagedExtensionVenv(root=tmp_path / "venv").ensure_manifest_dependencies(manifest)
