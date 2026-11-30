"""Managed ``<brave home>/.venv`` that holds third-party dependencies of extensions."""

from __future__ import annotations

import importlib
import importlib.metadata
import logging
from pathlib import Path
import subprocess
import sys
import zipfile

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave_core_sdk.extension_cli.pyproject_reader import PyprojectReader
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.secrets.home_path import brave_home

log: logging.Logger = logging.getLogger(__name__)

_VENV_DIR_NAME = ".venv"
_INSTALL_TIMEOUT_SECONDS = 300
# Runtime-owned distributions come from the running BRAVE install, never from the managed venv.
_RUNTIME_OWNED = frozenset(
    {"brave-core", "brave-core-sdk", "brave-tui-sdk", "brave-tui-devtools-sdk", "brave-agents-sdk"}
)


class ManagedExtensionVenv:
    """Install extension dependencies into the managed venv and expose it to imports."""

    def __init__(self, root: Path | None = None) -> None:
        self._root: Path | None = root

    @property
    def root(self) -> Path:
        """Return the venv directory, ``<brave home>/.venv`` unless overridden."""
        if self._root is not None:
            return self._root
        return brave_home() / _VENV_DIR_NAME

    def python(self) -> Path:
        """Return the venv interpreter path."""
        if sys.platform == "win32":
            return self.root / "Scripts" / "python.exe"
        return self.root / "bin" / "python"

    def activate(self) -> None:
        """Make packages installed in the managed venv importable by this process."""
        site_packages = self._site_packages()
        if site_packages is None:
            return
        entry = str(site_packages)
        if entry not in sys.path:
            # Appended so the running BRAVE runtime keeps precedence over venv packages.
            sys.path.append(entry)
            importlib.invalidate_caches()

    def ensure_manifest_dependencies(self, manifest: ExtensionManifest) -> None:
        """Install the missing ``[project] dependencies`` of the manifest's extension."""
        self.activate()
        if manifest.source_path is None:
            return
        pyproject = manifest.source_path.parent / "pyproject.toml"
        if not pyproject.is_file():
            return
        missing = self._missing_requirements(manifest.name, pyproject)
        if not missing:
            return
        self._create_venv_if_missing()
        self._install(manifest.name, missing)
        self.activate()
        if self._site_packages() is None:
            raise RuntimeError(
                f"managed extension venv at {self.root} uses a different Python version "
                f"than this runtime; delete {self.root} and retry"
            )

    def install_wheel(self, extension_name: str, wheel: Path) -> None:
        """Install a built extension wheel and its missing third-party dependencies with uv."""
        self._create_venv_if_missing()
        python = str(self.python())
        self._install_with_uv(extension_name, python, [str(wheel)], extra_flags=("--no-deps", "--reinstall"))
        missing = self._unsatisfied(self._wheel_requirements(extension_name, wheel))
        if missing:
            self._install_with_uv(extension_name, python, missing)
        self.activate()

    def _missing_requirements(self, extension_name: str, pyproject: Path) -> list[str]:
        try:
            declared = PyprojectReader.declared_requirements(pyproject)
        except ExtensionCliError as exc:
            raise InvalidManifestError(f"extension '{extension_name}': {exc}") from exc
        return self._unsatisfied(declared)

    @staticmethod
    def _wheel_requirements(extension_name: str, wheel: Path) -> list[str]:
        try:
            with zipfile.ZipFile(wheel) as archive:
                metadata_name = next(
                    (n for n in archive.namelist() if n.endswith(".dist-info/METADATA")), None
                )
                if metadata_name is None:
                    raise InvalidManifestError(f"extension '{extension_name}': wheel has no METADATA")
                metadata = archive.read(metadata_name).decode("utf-8")
        except (zipfile.BadZipFile, UnicodeDecodeError) as exc:
            raise InvalidManifestError(f"extension '{extension_name}': invalid wheel {wheel}: {exc}") from exc
        return [
            line.removeprefix("Requires-Dist:").strip()
            for line in metadata.splitlines()
            if line.startswith("Requires-Dist:")
        ]

    def _unsatisfied(self, declared: list[str]) -> list[str]:
        missing: list[str] = []
        for entry in declared:
            requirement = Requirement(entry)
            if canonicalize_name(requirement.name) in _RUNTIME_OWNED:
                continue
            if requirement.marker is not None and not requirement.marker.evaluate():
                continue
            if self._is_satisfied(requirement):
                continue
            missing.append(entry)
        return missing

    @staticmethod
    def _is_satisfied(requirement: Requirement) -> bool:
        try:
            installed = importlib.metadata.version(requirement.name)
        except importlib.metadata.PackageNotFoundError:
            return False
        return requirement.specifier.contains(installed, prereleases=True)

    def _create_venv_if_missing(self) -> None:
        if self.python().is_file():
            return
        result = self._run([sys.executable, "-m", "venv", str(self.root)])
        if result.returncode != 0:
            detail = self._failure_detail(result, "venv creation failed")
            raise RuntimeError(f"failed to create managed extension venv at {self.root}: {detail}")
        log.info("created managed extension venv at %s", self.root)

    def _install(self, extension_name: str, requirements: list[str]) -> None:
        python = str(self.python())
        result = self._run([python, "-m", "pip", "install", *requirements])
        if result.returncode == 0:
            log.info(
                "installed dependencies %s for extension '%s' into %s",
                requirements,
                extension_name,
                self.root,
            )
            return
        if "No module named pip" not in (result.stderr or ""):
            detail = self._failure_detail(result, "pip install failed")
            raise RuntimeError(
                f"failed to install dependencies {requirements} for extension '{extension_name}': {detail}"
            )
        self._install_with_uv(extension_name, python, requirements)

    def _install_with_uv(
        self,
        extension_name: str,
        python: str,
        requirements: list[str],
        extra_flags: tuple[str, ...] = (),
    ) -> None:
        command = ["uv", "--system-certs", "pip", "install", "--python", python, *extra_flags, *requirements]
        try:
            result = self._run(command)
        except FileNotFoundError as exc:
            raise RuntimeError(
                f"failed to install dependencies {requirements} for extension "
                f"'{extension_name}': pip is missing in {self.root} and uv is not installed"
            ) from exc
        if result.returncode != 0:
            detail = self._failure_detail(result, "uv pip install failed")
            raise RuntimeError(
                f"failed to install dependencies {requirements} for extension '{extension_name}': {detail}"
            )
        log.info(
            "installed dependencies %s for extension '%s' into %s with uv",
            requirements,
            extension_name,
            self.root,
        )

    def _site_packages(self) -> Path | None:
        expected = f"python{sys.version_info.major}.{sys.version_info.minor}"
        posix = self.root / "lib" / expected / "site-packages"
        if posix.is_dir():
            return posix
        windows = self.root / "Lib" / "site-packages"
        if windows.is_dir():
            return windows
        return None

    @staticmethod
    def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            timeout=_INSTALL_TIMEOUT_SECONDS,
        )

    @staticmethod
    def _failure_detail(result: subprocess.CompletedProcess[str], default: str) -> str:
        return (result.stderr or result.stdout or default).strip()
