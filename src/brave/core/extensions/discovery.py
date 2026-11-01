"""Discovery of installed extensions from manifest files and directories."""

from __future__ import annotations

import logging
from collections.abc import Iterable, Iterator
from pathlib import Path

from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.manifest import ExtensionManifest

log = logging.getLogger(__name__)
MANIFEST_FILENAMES = ("extension.yaml", "extension.yml", "extension.json")


class ExtensionDiscovery:
    """Discover extension manifests from filesystem sources."""

    def __call__(self, paths: Iterable[str | Path]) -> list[ExtensionManifest]:
        manifests: list[ExtensionManifest] = []
        seen: dict[str, Path] = {}
        for raw in self._as_paths(paths):
            if not raw.exists():
                raise FileNotFoundError(f"discovery path does not exist: {raw}")
            for source in self._manifest_candidates(raw):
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

    def _manifest_candidates(self, path: Path) -> list[Path]:
        if path.is_file():
            return [path]
        return sorted(
            candidate
            for candidate in path.rglob("*")
            if candidate.is_file() and candidate.name in MANIFEST_FILENAMES
        )

    def _as_paths(self, paths: Iterable[str | Path]) -> Iterator[Path]:
        for raw in paths:
            yield Path(raw)


discover_extensions = ExtensionDiscovery()
