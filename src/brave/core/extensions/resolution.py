"""Extension source resolution and dependency installation helpers."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping
import importlib.metadata
from pathlib import Path
import re
import subprocess
import sys

from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError
from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.discovery import MANIFEST_FILENAMES, discover_extensions
from brave.core.extensions.managed_venv import ManagedExtensionVenv
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.registry import ExtensionRegistry
from brave.core.extensions.zip_extractor import ExtensionZipExtractor

_SCHEME_RE = re.compile(r"^(local|git|pypi|zip):(.*)$")
_INSTALL_COMMAND_TIMEOUT_SECONDS = 300


class ExtensionSourceResolutionService:
    """Resolves extension source references into a validated registry."""

    @classmethod
    def build_extension_registry_from_sources(
        cls,
        paths: Iterable[str | Path],
        known: ExtensionRegistry | None = None,
    ) -> ExtensionRegistry:
        """Resolve extension sources, then register all reachable manifests.

        Initial sources may be raw local paths or prefixed references:
        - ``local:<path>``
        - ``pypi:<package>==<version>``
        - ``git:<repo-url>``
        - ``zip:<zip-file-path>``

        Dependencies declared in manifests are recursively resolved when they
        carry a ``source`` reference. A dependency without a source may be
        satisfied by a manifest in ``known``, for example an extension that is
        already loaded.
        """
        manifests: dict[str, ExtensionManifest] = {}
        pending: deque[tuple[str, Path | None, str | None, str | None]] = deque(
            (str(raw), None, None, None) for raw in paths
        )
        seen_sources: set[tuple[str, str | None, str | None]] = set()

        while pending:
            source_ref, base_dir, expected_name, expected_version = pending.popleft()
            if cls._is_already_resolved(manifests, expected_name, expected_version):
                continue
            source_key = (f"{base_dir}:{source_ref}", expected_name, expected_version)
            if source_key in seen_sources:
                continue
            seen_sources.add(source_key)

            source_paths = cls.resolve_source_paths(
                source_ref=source_ref,
                base_dir=base_dir,
                expected_name=expected_name,
                expected_version=expected_version,
            )
            discovered = discover_extensions(source_paths)
            selected = cls._select_discovered_manifests(
                source_ref=source_ref,
                discovered=discovered,
                expected_name=expected_name,
            )

            for manifest in selected:
                cls._register_manifest_and_queue_dependencies(
                    manifests=manifests,
                    pending=pending,
                    manifest=manifest,
                    expected_name=expected_name,
                    expected_version=expected_version,
                )

        registry = ExtensionRegistry()
        for name in sorted(manifests):
            registry.register(manifests[name])
        cls.validate_registry_dependencies(registry, known)
        return registry

    @staticmethod
    def _is_already_resolved(
        manifests: Mapping[str, ExtensionManifest],
        expected_name: str | None,
        expected_version: str | None,
    ) -> bool:
        """Return True when a local or earlier source already provides the expected extension."""
        if expected_name is None:
            return False
        resolved = manifests.get(expected_name)
        if resolved is None:
            return False
        return expected_version is None or resolved.version == expected_version

    @classmethod
    def _select_discovered_manifests(
        cls,
        *,
        source_ref: str,
        discovered: list[ExtensionManifest],
        expected_name: str | None,
    ) -> list[ExtensionManifest]:
        if expected_name is None:
            return discovered
        selected = [manifest for manifest in discovered if manifest.name == expected_name]
        if selected:
            return selected
        raise InvalidManifestError(f"source '{source_ref}' did not provide extension '{expected_name}'")

    @classmethod
    def _register_manifest_and_queue_dependencies(
        cls,
        *,
        manifests: dict[str, ExtensionManifest],
        pending: deque[tuple[str, Path | None, str | None, str | None]],
        manifest: ExtensionManifest,
        expected_name: str | None,
        expected_version: str | None,
    ) -> None:
        cls.validate_expected_version(manifest, expected_name, expected_version)
        existing = manifests.get(manifest.name)
        if existing is not None:
            if existing.version != manifest.version:
                raise InvalidManifestError(
                    f"extension '{manifest.name}' resolved with conflicting versions "
                    f"('{existing.version}' vs '{manifest.version}')"
                )
            return
        manifests[manifest.name] = manifest
        ManagedExtensionVenv().ensure_manifest_dependencies(manifest)

        manifest_base = manifest.source_path.parent if manifest.source_path is not None else None
        for dependency in manifest.dependency_specs:
            if not dependency.source:
                continue
            cls.queue_dependency_source(
                manifests=manifests,
                pending=pending,
                source=dependency.source,
                base_dir=manifest_base,
                dependency_name=dependency.name,
                dependency_version=dependency.version,
            )

    @staticmethod
    def queue_dependency_source(
        *,
        manifests: Mapping[str, ExtensionManifest],
        pending: list[tuple[str, Path | None, str | None, str | None]],
        source: str,
        base_dir: Path | None,
        dependency_name: str,
        dependency_version: str,
    ) -> None:
        """Queue a dependency source when it is not already resolved at the expected version."""
        resolved = manifests.get(dependency_name)
        if resolved is not None and resolved.version == dependency_version:
            return
        pending.append((source, base_dir, dependency_name, dependency_version))

    @classmethod
    def resolve_source_paths(
        cls,
        source_ref: str,
        base_dir: Path | None,
        expected_name: str | None,
        expected_version: str | None,
    ) -> list[Path]:
        """Resolve one source reference into candidate manifest paths."""
        match = _SCHEME_RE.match(source_ref)
        if not match:
            return [cls.resolve_plain_local(source_ref, base_dir)]

        scheme = match.group(1)
        payload = match.group(2).strip()
        if not payload:
            raise InvalidManifestError(f"source reference '{source_ref}' is missing payload")

        if scheme == "local":
            return [cls.resolve_plain_local(payload, base_dir)]
        if scheme == "zip":
            archive = cls.resolve_plain_local(payload, base_dir)
            return [ExtensionZipExtractor.extract(archive)]
        if scheme == "pypi":
            package, package_version = cls.split_package_pin(payload)
            if expected_version is not None:
                if package_version is not None and package_version != expected_version:
                    raise InvalidManifestError(
                        f"source pin for '{expected_name}' conflicts with dependency version "
                        f"('{package_version}' vs '{expected_version}')"
                    )
                package_version = expected_version
            if package_version is None:
                raise InvalidManifestError(
                    "pypi source must include an exact version pin, for example pypi:my-extension==1.2.3"
                )
            requirement = f"{package}=={package_version}"
            return cls.install_and_collect_manifests(
                install_target=requirement,
                package_hint=package,
                expected_name=expected_name,
                expected_version=expected_version,
                required_version=package_version,
            )
        if scheme == "git":
            requirement = payload if payload.startswith("git+") else f"git+{payload}"
            return cls.install_and_collect_manifests(
                install_target=requirement,
                package_hint=None,
                expected_name=expected_name,
                expected_version=expected_version,
            )

        raise InvalidManifestError(f"unsupported source scheme: {scheme}")

    @staticmethod
    def resolve_plain_local(value: str, base_dir: Path | None) -> Path:
        """Resolve a local path string relative to a base directory."""
        candidate = Path(value).expanduser()
        if not candidate.is_absolute() and base_dir is not None:
            candidate = (base_dir / candidate).resolve()
        if not candidate.exists():
            raise InvalidManifestError(
                f"extension source path does not exist: {candidate}; "
                "fix: pass an existing folder, archive, or local:<path> source"
            )
        return candidate

    @staticmethod
    def split_package_pin(payload: str) -> tuple[str, str | None]:
        """Split a package pin payload into package and optional version."""
        if "==" not in payload:
            return payload.strip(), None
        package, _, version = payload.partition("==")
        return package.strip(), version.strip()

    @classmethod
    def install_and_collect_manifests(
        cls,
        install_target: str,
        package_hint: str | None,
        expected_name: str | None,
        expected_version: str | None,
        required_version: str | None = None,
    ) -> list[Path]:
        """Install one source target and collect discovered extension manifests.

        When ``required_version`` already matches the installed distribution,
        the install is skipped and the installed manifests are used.
        """
        before = cls.distribution_versions()
        already_installed = (
            package_hint is not None
            and required_version is not None
            and before.get(cls.normalize_dist_name(package_hint)) == required_version
        )
        if not already_installed:
            cls.pip_install(install_target)
        after = cls.distribution_versions()
        changed = cls._changed_distributions(before, after, package_hint)
        paths = cls._manifest_paths_for_distributions(changed)
        if not paths:
            paths = cls._fallback_manifest_paths(expected_name, package_hint)
        if not paths:
            paths = cls.manifests_from_all_distributions()

        unique = sorted({path.resolve() for path in paths if path.is_file()})
        if not unique:
            raise InvalidManifestError(
                f"installed source '{install_target}' but found no extension manifests"
            )

        if expected_name is not None:
            manifests = [ExtensionManifest.from_file(path) for path in unique]
            filtered = [manifest.source_path for manifest in manifests if manifest.name == expected_name]
            if filtered:
                unique = [path for path in filtered if path is not None]
        if expected_version is not None and expected_name is not None and not unique:
            raise InvalidManifestError(
                f"installed source '{install_target}' but no manifest matched "
                f"'{expected_name}=={expected_version}'"
            )
        return unique

    @classmethod
    def _changed_distributions(
        cls,
        before: dict[str, str],
        after: dict[str, str],
        package_hint: str | None,
    ) -> set[str]:
        changed = {name for name, version in after.items() if name not in before or before[name] != version}
        if package_hint:
            changed.add(cls.normalize_dist_name(package_hint))
        return changed

    @classmethod
    def _manifest_paths_for_distributions(cls, distribution_names: set[str]) -> list[Path]:
        paths: list[Path] = []
        for dist_name in sorted(distribution_names):
            paths.extend(cls.manifests_from_distribution(dist_name))
        return paths

    @classmethod
    def _fallback_manifest_paths(cls, expected_name: str | None, package_hint: str | None) -> list[Path]:
        fallback_distributions: set[str] = set()
        if expected_name:
            fallback_distributions.add(cls.normalize_dist_name(expected_name))
            if expected_name.startswith("brave-extension-"):
                fallback_distributions.add(
                    cls.normalize_dist_name(expected_name.removeprefix("brave-extension-"))
                )
        if package_hint:
            fallback_distributions.add(cls.normalize_dist_name(package_hint))
        return cls._manifest_paths_for_distributions(fallback_distributions)

    @classmethod
    def pip_install(cls, target: str) -> None:
        """Install a package via pip, then uv fallback when pip module is missing."""
        pip_command = [sys.executable, "-m", "pip", "install", target]
        pip_result = cls.run_install_command(pip_command)
        if pip_result.returncode == 0:
            return

        pip_detail = cls.install_failure_detail(pip_result, "pip install failed")
        if cls.pip_module_missing(pip_result):
            uv_command = ["uv", "--system-certs", "pip", "install", target]
            try:
                uv_result = cls.run_install_command(uv_command)
            except FileNotFoundError as exc:
                raise RuntimeError(
                    f"failed to install extension source '{target}': {pip_detail}; "
                    "fallback installer unavailable: uv not found"
                ) from exc
            if uv_result.returncode == 0:
                return
            uv_detail = cls.install_failure_detail(uv_result, "uv pip install failed")
            raise RuntimeError(
                f"failed to install extension source '{target}': {pip_detail}; "
                f"fallback uv install failed: {uv_detail}"
            )

        raise RuntimeError(f"failed to install extension source '{target}': {pip_detail}")

    @staticmethod
    def run_install_command(command: list[str]) -> subprocess.CompletedProcess[str]:
        """Run one installer command and return the subprocess result."""
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            timeout=_INSTALL_COMMAND_TIMEOUT_SECONDS,
        )

    @staticmethod
    def install_failure_detail(result: subprocess.CompletedProcess[str], default: str) -> str:
        """Build readable install failure output detail."""
        return (result.stderr or result.stdout or default).strip()

    @staticmethod
    def pip_module_missing(result: subprocess.CompletedProcess[str]) -> bool:
        """Check whether install output shows pip is unavailable."""
        output = f"{result.stderr}\n{result.stdout}".lower()
        return "no module named pip" in output

    @classmethod
    def distribution_versions(cls) -> dict[str, str]:
        """Snapshot currently installed distribution normalized names and versions."""
        versions: dict[str, str] = {}
        for dist in importlib.metadata.distributions():
            name = dist.metadata.get("Name")
            if isinstance(name, str) and name.strip():
                versions[cls.normalize_dist_name(name)] = dist.version
        return versions

    @classmethod
    def manifests_from_distribution(cls, dist_name: str) -> list[Path]:
        """Return extension manifest files discovered in one distribution."""
        try:
            dist = importlib.metadata.distribution(dist_name)
        except importlib.metadata.PackageNotFoundError:
            return []
        files = dist.files or []
        manifests: list[Path] = []
        for file_ref in files:
            if Path(str(file_ref)).name not in MANIFEST_FILENAMES:
                continue
            candidate = Path(dist.locate_file(file_ref))
            if candidate.is_file():
                manifests.append(candidate)
        return manifests

    @classmethod
    def manifests_from_all_distributions(cls) -> list[Path]:
        """Return extension manifests discovered from all installed distributions."""
        manifests: list[Path] = []
        for dist in importlib.metadata.distributions():
            name = dist.metadata.get("Name")
            if not isinstance(name, str) or not name.strip():
                continue
            manifests.extend(cls.manifests_from_distribution(cls.normalize_dist_name(name)))
        return manifests

    @staticmethod
    def normalize_dist_name(name: str) -> str:
        """Normalize package/distribution names for stable map keys."""
        return re.sub(r"[-_.]+", "-", name.strip().lower())

    @staticmethod
    def validate_expected_version(
        manifest: ExtensionManifest,
        expected_name: str | None,
        expected_version: str | None,
    ) -> None:
        """Validate a manifest version against dependency expectation."""
        if expected_name is not None and manifest.name != expected_name:
            return
        if expected_version is not None and manifest.version != expected_version:
            raise InvalidManifestError(
                f"extension '{manifest.name}' resolved at version '{manifest.version}' "
                f"but '{expected_version}' was required"
            )

    @staticmethod
    def validate_registry_dependencies(
        registry: ExtensionRegistry,
        known: ExtensionRegistry | None = None,
    ) -> None:
        """Ensure discovered registry dependencies are present and version-consistent.

        A dependency missing from ``registry`` may be satisfied by ``known``.
        """
        for name in registry.names:
            manifest = registry.get(name)
            expected_by_name = {dep.name: dep for dep in manifest.dependency_specs}
            for dep_name in manifest.dependencies:
                dependency = expected_by_name[dep_name]
                if registry.has(dep_name):
                    actual = registry.get(dep_name).version
                elif known is not None and known.has(dep_name):
                    actual = known.get(dep_name).version
                else:
                    source_hint = dependency.source or "<missing source>"
                    raise ExtensionNotFoundError(
                        f"extension '{manifest.name}' requires '{dep_name}=={dependency.version}' "
                        f"but it was not discovered; source hint: {source_hint}"
                    )
                if actual != dependency.version:
                    raise InvalidManifestError(
                        f"extension '{manifest.name}' requires '{dep_name}=={dependency.version}' "
                        f"but discovered '{actual}'"
                    )


build_extension_registry_from_sources = ExtensionSourceResolutionService.build_extension_registry_from_sources
_resolve_source_paths = ExtensionSourceResolutionService.resolve_source_paths
_resolve_plain_local = ExtensionSourceResolutionService.resolve_plain_local
_split_package_pin = ExtensionSourceResolutionService.split_package_pin
_install_and_collect_manifests = ExtensionSourceResolutionService.install_and_collect_manifests
_pip_install = ExtensionSourceResolutionService.pip_install
_run_install_command = ExtensionSourceResolutionService.run_install_command
_install_failure_detail = ExtensionSourceResolutionService.install_failure_detail
_pip_module_missing = ExtensionSourceResolutionService.pip_module_missing
_distribution_versions = ExtensionSourceResolutionService.distribution_versions
_manifests_from_distribution = ExtensionSourceResolutionService.manifests_from_distribution
_manifests_from_all_distributions = ExtensionSourceResolutionService.manifests_from_all_distributions
_normalize_dist_name = ExtensionSourceResolutionService.normalize_dist_name
_validate_expected_version = ExtensionSourceResolutionService.validate_expected_version
_validate_registry_dependencies = ExtensionSourceResolutionService.validate_registry_dependencies
