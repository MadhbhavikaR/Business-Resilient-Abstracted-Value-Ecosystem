"""Extension source resolution and dependency installation helpers."""

from __future__ import annotations

from collections.abc import Iterable
import importlib.metadata
from pathlib import Path
import re
import subprocess
import sys

from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError
from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.discovery import MANIFEST_FILENAMES, discover_extensions
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.registry import ExtensionRegistry

_SCHEME_RE = re.compile(r"^(local|git|pypi|zip):(.*)$")


def build_extension_registry_from_sources(paths: Iterable[str | Path]) -> ExtensionRegistry:
    """Resolve extension sources, then register all reachable manifests.

    Initial sources may be raw local paths or prefixed references:
    - ``local:<path>``
    - ``pypi:<package>==<version>``
    - ``git:<repo-url>``
    - ``zip:<zip-file-path>``

    Dependencies declared in manifests are recursively resolved when they
    carry a ``source`` reference.
    """
    manifests: dict[str, ExtensionManifest] = {}
    pending: list[tuple[str, Path | None, str | None, str | None]] = [
        (str(raw), None, None, None) for raw in paths
    ]
    seen_sources: set[tuple[str, str | None, str | None]] = set()

    while pending:
        source_ref, base_dir, expected_name, expected_version = pending.pop(0)
        source_key = (f"{base_dir}:{source_ref}", expected_name, expected_version)
        if source_key in seen_sources:
            continue
        seen_sources.add(source_key)

        source_paths = _resolve_source_paths(
            source_ref=source_ref,
            base_dir=base_dir,
            expected_name=expected_name,
            expected_version=expected_version,
        )
        discovered = discover_extensions(source_paths)
        selected = discovered
        if expected_name is not None:
            selected = [manifest for manifest in discovered if manifest.name == expected_name]
            if not selected:
                raise InvalidManifestError(
                    f"source '{source_ref}' did not provide extension '{expected_name}'"
                )

        for manifest in selected:
            _validate_expected_version(manifest, expected_name, expected_version)
            existing = manifests.get(manifest.name)
            if existing is not None:
                if existing.version != manifest.version:
                    raise InvalidManifestError(
                        f"extension '{manifest.name}' resolved with conflicting versions "
                        f"('{existing.version}' vs '{manifest.version}')"
                    )
                continue
            manifests[manifest.name] = manifest

            manifest_base = None
            if manifest.source_path is not None:
                manifest_base = manifest.source_path.parent
            for dependency in manifest.dependency_specs:
                if dependency.source:
                    resolved = manifests.get(dependency.name)
                    if resolved is not None and resolved.version == dependency.version:
                        continue
                    pending.append(
                        (
                            dependency.source,
                            manifest_base,
                            dependency.name,
                            dependency.version,
                        )
                    )

    registry = ExtensionRegistry()
    for name in sorted(manifests):
        registry.register(manifests[name])
    _validate_registry_dependencies(registry)
    return registry


def _resolve_source_paths(
    source_ref: str,
    base_dir: Path | None,
    expected_name: str | None,
    expected_version: str | None,
) -> list[Path]:
    match = _SCHEME_RE.match(source_ref)
    if not match:
        return [_resolve_plain_local(source_ref, base_dir)]

    scheme = match.group(1)
    payload = match.group(2).strip()
    if not payload:
        raise InvalidManifestError(f"source reference '{source_ref}' is missing payload")

    if scheme == "local":
        return [_resolve_plain_local(payload, base_dir)]
    if scheme == "zip":
        archive = _resolve_plain_local(payload, base_dir)
        return _install_and_collect_manifests(
            install_target=str(archive),
            package_hint=None,
            expected_name=expected_name,
            expected_version=expected_version,
        )
    if scheme == "pypi":
        package, package_version = _split_package_pin(payload)
        if expected_version is not None:
            if package_version is not None and package_version != expected_version:
                raise InvalidManifestError(
                    f"source pin for '{expected_name}' conflicts with dependency version "
                    f"('{package_version}' vs '{expected_version}')"
                )
            package_version = expected_version
        if package_version is None:
            raise InvalidManifestError(
                "pypi source must include an exact version pin, for example "
                "pypi:my-extension==1.2.3"
            )
        requirement = f"{package}=={package_version}"
        return _install_and_collect_manifests(
            install_target=requirement,
            package_hint=package,
            expected_name=expected_name,
            expected_version=expected_version,
        )
    if scheme == "git":
        requirement = payload if payload.startswith("git+") else f"git+{payload}"
        return _install_and_collect_manifests(
            install_target=requirement,
            package_hint=None,
            expected_name=expected_name,
            expected_version=expected_version,
        )

    raise InvalidManifestError(f"unsupported source scheme: {scheme}")


def _resolve_plain_local(value: str, base_dir: Path | None) -> Path:
    candidate = Path(value).expanduser()
    if not candidate.is_absolute() and base_dir is not None:
        candidate = (base_dir / candidate).resolve()
    if not candidate.exists():
        raise FileNotFoundError(f"extension source path does not exist: {candidate}")
    return candidate


def _split_package_pin(payload: str) -> tuple[str, str | None]:
    if "==" not in payload:
        return payload.strip(), None
    package, _, version = payload.partition("==")
    return package.strip(), version.strip()


def _install_and_collect_manifests(
    install_target: str,
    package_hint: str | None,
    expected_name: str | None,
    expected_version: str | None,
) -> list[Path]:
    before = _distribution_versions()
    _pip_install(install_target)
    after = _distribution_versions()

    changed = {
        name for name, version in after.items() if name not in before or before[name] != version
    }
    if package_hint:
        changed.add(_normalize_dist_name(package_hint))

    paths: list[Path] = []
    for dist_name in sorted(changed):
        paths.extend(_manifests_from_distribution(dist_name))

    if not paths:
        paths = _manifests_from_all_distributions()

    unique = sorted({path.resolve() for path in paths if path.is_file()})
    if not unique:
        raise InvalidManifestError(
            f"installed source '{install_target}' but found no extension manifests"
        )

    # Fast pre-filter to reduce downstream duplicate parse attempts.
    if expected_name is not None:
        manifests = [ExtensionManifest.from_file(path) for path in unique]
        filtered = [
            manifest.source_path for manifest in manifests if manifest.name == expected_name
        ]
        if filtered:
            unique = [path for path in filtered if path is not None]
    if expected_version is not None and expected_name is not None and not unique:
        raise InvalidManifestError(
            f"installed source '{install_target}' but no manifest matched "
            f"'{expected_name}=={expected_version}'"
        )
    return unique


def _pip_install(target: str) -> None:
    pip_command = [sys.executable, "-m", "pip", "install", target]
    pip_result = _run_install_command(pip_command)
    if pip_result.returncode == 0:
        return

    pip_detail = _install_failure_detail(pip_result, "pip install failed")
    if _pip_module_missing(pip_result):
        uv_command = ["uv", "--system-certs", "pip", "install", target]
        try:
            uv_result = _run_install_command(uv_command)
        except FileNotFoundError as exc:
            raise RuntimeError(
                f"failed to install extension source '{target}': {pip_detail}; "
                "fallback installer unavailable: uv not found"
            ) from exc
        if uv_result.returncode == 0:
            return
        uv_detail = _install_failure_detail(uv_result, "uv pip install failed")
        raise RuntimeError(
            f"failed to install extension source '{target}': {pip_detail}; "
            f"fallback uv install failed: {uv_detail}"
        )

    raise RuntimeError(f"failed to install extension source '{target}': {pip_detail}")


def _run_install_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - controlled command vector from resolver installer.
        command,
        capture_output=True,
        text=True,
        check=False,
    )


def _install_failure_detail(result: subprocess.CompletedProcess[str], default: str) -> str:
    return (result.stderr or result.stdout or default).strip()


def _pip_module_missing(result: subprocess.CompletedProcess[str]) -> bool:
    output = f"{result.stderr}\n{result.stdout}".lower()
    return "no module named pip" in output


def _distribution_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    for dist in importlib.metadata.distributions():
        name = dist.metadata.get("Name")
        if isinstance(name, str) and name.strip():
            versions[_normalize_dist_name(name)] = dist.version
    return versions


def _manifests_from_distribution(dist_name: str) -> list[Path]:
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


def _manifests_from_all_distributions() -> list[Path]:
    manifests: list[Path] = []
    for dist in importlib.metadata.distributions():
        name = dist.metadata.get("Name")
        if not isinstance(name, str) or not name.strip():
            continue
        manifests.extend(_manifests_from_distribution(_normalize_dist_name(name)))
    return manifests


def _normalize_dist_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def _validate_expected_version(
    manifest: ExtensionManifest,
    expected_name: str | None,
    expected_version: str | None,
) -> None:
    if expected_name is not None and manifest.name != expected_name:
        return
    if expected_version is not None and manifest.version != expected_version:
        raise InvalidManifestError(
            f"extension '{manifest.name}' resolved at version '{manifest.version}' "
            f"but '{expected_version}' was required"
        )


def _validate_registry_dependencies(registry: ExtensionRegistry) -> None:
    for name in registry.names:
        manifest = registry.get(name)
        expected_by_name = {dep.name: dep for dep in manifest.dependency_specs}
        for dep_name in manifest.dependencies:
            if not registry.has(dep_name):
                dependency = expected_by_name[dep_name]
                source_hint = dependency.source or "<missing source>"
                raise ExtensionNotFoundError(
                    f"extension '{manifest.name}' requires '{dep_name}=={dependency.version}' "
                    f"but it was not discovered; source hint: {source_hint}"
                )
            actual = registry.get(dep_name).version
            dependency = expected_by_name[dep_name]
            if actual != dependency.version:
                raise InvalidManifestError(
                    f"extension '{manifest.name}' requires '{dep_name}=={dependency.version}' "
                    f"but discovered '{actual}'"
                )
