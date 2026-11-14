"""Build a distributable zip archive for a validated extension."""

from __future__ import annotations

import zipfile
from pathlib import Path

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave_core_sdk.extension_cli.extension_validator import ExtensionValidator
from brave_core_sdk.extension_cli.manifest_document import find_manifest, read_manifest_document

_INCLUDED_DIRS: tuple[str, ...] = ("src", "resources", "docs", "workflows")
_INCLUDED_FILES: tuple[str, ...] = (
    "README.md",
    "pyproject.toml",
    "config.yaml",
    "config.yml",
    "config.json",
)
_EXCLUDED_PARTS: frozenset[str] = frozenset({"__pycache__", ".pytest_cache"})
_EXCLUDED_SUFFIXES: tuple[str, ...] = (".pyc",)


class ExtensionPackager:
    """Validate an extension, then write ``dist/<name>-<version>.zip``."""

    def __init__(self, validator: ExtensionValidator | None = None) -> None:
        """Use the default validator unless a test supplies one."""
        self._validator: ExtensionValidator = validator or ExtensionValidator()

    def package(self, root: Path) -> Path:
        """Create the archive and return its path."""
        result = self._validator.validate(root)
        if not result.is_valid:
            raise ExtensionCliError(
                message=(f"validation failed with {len(result.errors)} error(s); package was not built"),
                fix="Run 'brave-core-sdk extension validate' and fix every error first.",
            )
        manifest_path = find_manifest(root)
        if manifest_path is None:
            raise ExtensionCliError(
                message=f"no extension manifest found in {root}",
                fix="Run this command inside an extension directory.",
            )
        document = read_manifest_document(manifest_path)
        prefix = f"{document['name']}-{document['version']}"

        dist = root / "dist"
        dist.mkdir(exist_ok=True)
        archive_path = dist / f"{prefix}.zip"
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in self._collect(root, manifest_path):
                archive.write(path, arcname=f"{prefix}/{path.relative_to(root).as_posix()}")
        return archive_path

    def _collect(self, root: Path, manifest_path: Path) -> list[Path]:
        files: list[Path] = [manifest_path]
        for name in _INCLUDED_FILES:
            candidate = root / name
            if candidate.is_file():
                files.append(candidate)
        for directory in _INCLUDED_DIRS:
            base = root / directory
            if base.is_dir():
                files.extend(
                    path
                    for path in sorted(base.rglob("*"))
                    if path.is_file() and not self._excluded(path, root)
                )
        return files

    @staticmethod
    def _excluded(path: Path, root: Path) -> bool:
        relative = path.relative_to(root)
        if any(part in _EXCLUDED_PARTS for part in relative.parts):
            return True
        return path.suffix in _EXCLUDED_SUFFIXES
