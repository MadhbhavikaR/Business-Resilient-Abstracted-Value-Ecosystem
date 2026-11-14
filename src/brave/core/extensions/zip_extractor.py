"""Unpack a packaged extension archive into a folder the loader can import from."""

from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import tempfile
import zipfile

from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.discovery import MANIFEST_FILENAMES

_EXTRACT_ROOT_NAME = "brave-extension-archives"


class ExtensionZipExtractor:
    """Extract a ``zip:`` extension archive and return its project folder."""

    @classmethod
    def extract(cls, archive: Path) -> Path:
        """Unpack ``archive`` and return the folder that holds its extension manifest.

        The folder is kept on disk because the loader imports extension code from it.
        Each extraction replaces the previous one for the same archive path.
        """
        if not zipfile.is_zipfile(archive):
            raise InvalidManifestError(f"zip source is not a valid zip archive: {archive}")
        destination = cls._destination_for(archive)
        if destination.exists():
            shutil.rmtree(destination)
        destination.mkdir(parents=True)
        cls._extract_members(archive, destination)
        return cls._project_root(destination, archive)

    @staticmethod
    def _destination_for(archive: Path) -> Path:
        key = hashlib.sha256(str(archive.resolve()).encode("utf-8")).hexdigest()[:16]
        return Path(tempfile.gettempdir()) / _EXTRACT_ROOT_NAME / key

    @staticmethod
    def _extract_members(archive: Path, destination: Path) -> None:
        root = destination.resolve()
        with zipfile.ZipFile(archive) as bundle:
            for member in bundle.infolist():
                target = (destination / member.filename).resolve()
                if target != root and root not in target.parents:
                    raise InvalidManifestError(f"zip entry escapes the extraction folder: {member.filename}")
            bundle.extractall(destination)

    @staticmethod
    def _project_root(destination: Path, archive: Path) -> Path:
        subfolders = (child for child in sorted(destination.iterdir()) if child.is_dir())
        candidates = [destination, *subfolders]
        for candidate in candidates:
            if any((candidate / name).is_file() for name in MANIFEST_FILENAMES):
                return candidate
        raise InvalidManifestError(f"zip archive has no extension manifest: {archive}")
