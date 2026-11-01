"""Discovery of installed extensions from manifest files and directories."""

from __future__ import annotations

import logging

from collections.abc import Iterable, Iterator
from pathlib import Path

from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.manifest import ExtensionManifest


log = logging.getLogger(__name__)
MANIFEST_FILENAMES = ("extension.yaml", "extension.yml", "extension.json")


def _manifest_candidates(path: Path) -> list[Path]:
    """Manifest files for a discovery path.

    Directories are scanned recursively so a single configured path can
    hold many plugin folders; file paths are used as-is.
    """
    if path.is_file():
        return [path]
    return sorted(
        candidate
        for candidate in path.rglob("*")
        if candidate.is_file() and candidate.name in MANIFEST_FILENAMES
    )


def discover_extensions(paths: Iterable[str | Path]) -> list[ExtensionManifest]:
    """Discover extension manifests from file or directory paths.

    Each path may be a manifest file (parsed directly) or a directory
    scanned recursively for extension.yaml/.yml/.json; directories without
    any manifest contribute nothing. Missing paths raise FileNotFoundError
    and duplicate extension names raise InvalidManifestError. Results are
    sorted by extension name so discovery order is deterministic.
    """
    manifests: list[ExtensionManifest] = []
    seen: dict[str, Path] = {}
    for raw in _as_paths(paths):
        if not raw.exists():
            raise FileNotFoundError(f"discovery path does not exist: {raw}")
        for source in _manifest_candidates(raw):
            manifest = ExtensionManifest.from_file(source)
            if manifest.name in seen:
                raise InvalidManifestError(
                    f"duplicate extension name '{manifest.name}' "
                    f"({seen[manifest.name]} and {source})"
                )
            seen[manifest.name] = source
            manifests.append(manifest)
    found = sorted(manifests, key=lambda manifest: manifest.name)
    log.debug("discovered %d extensions", len(found))
    return found


def _as_paths(paths: Iterable[str | Path]) -> Iterator[Path]:
    """Yield each discovery path as a Path."""
    for raw in paths:
        yield Path(raw)
