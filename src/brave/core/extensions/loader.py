"""Loading of extension entry points into contract instances."""

from __future__ import annotations

import importlib
import logging
from pathlib import Path
import sys
from types import ModuleType

from brave.core.exceptions.extension_load_error import ExtensionLoadError
from brave_core_sdk.extension import ExtensionContract
from brave.core.extensions.managed_venv import ManagedExtensionVenv
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.tui_sdk_range_check import TuiSdkRangeCheck

log: logging.Logger = logging.getLogger(__name__)


class ExtensionLoader:
    """Load extension contracts from manifest entry points."""

    def __call__(self, manifest: ExtensionManifest) -> ExtensionContract:
        if ":" not in manifest.entry_point:
            raise ExtensionLoadError(
                f"entry_point '{manifest.entry_point}' must be a dotted 'module:attribute' path"
            )

        module_name, _, attribute = manifest.entry_point.partition(":")
        ManagedExtensionVenv().activate()
        TuiSdkRangeCheck().check(manifest)
        self._ensure_importable(manifest)
        try:
            module: ModuleType = importlib.import_module(module_name)
        except ImportError as exc:
            missing = getattr(exc, "name", None)
            if missing and missing.split(".")[0] != module_name.split(".")[0]:
                raise ExtensionLoadError(
                    f"cannot import entry point module '{module_name}': missing module "
                    f"'{missing}' for extension '{manifest.name}'. Install the package that "
                    "provides it, add it to [project] dependencies in the extension's "
                    "pyproject.toml, then reinstall the extension."
                ) from exc
            raise ExtensionLoadError(f"cannot import entry point module '{module_name}': {exc}") from exc

        try:
            target: object = getattr(module, attribute)
        except AttributeError as exc:
            raise ExtensionLoadError(
                f"entry point module '{module_name}' has no attribute '{attribute}'"
            ) from exc

        if not callable(target):
            raise ExtensionLoadError(f"entry point '{manifest.entry_point}' is not callable")

        instance = target()
        if not isinstance(instance, ExtensionContract):
            raise ExtensionLoadError(
                f"entry point '{manifest.entry_point}' did not produce an "
                f"ExtensionContract (got {type(instance).__name__})"
            )

        if instance.name != manifest.name:
            raise ExtensionLoadError(
                f"extension name mismatch: manifest declares '{manifest.name}', "
                f"contract reports '{instance.name}'"
            )

        log.debug(
            "loaded extension '%s' from entry point '%s'",
            manifest.name,
            manifest.entry_point,
        )
        return instance

    def _ensure_importable(self, manifest: ExtensionManifest) -> None:
        if manifest.source_path is None:
            return

        manifest_dir: Path = manifest.source_path.parent.resolve()
        source_root: Path = manifest_dir / "src"
        module_name: str = manifest.entry_point.partition(":")[0].strip()
        top_level: str = module_name.split(".", 1)[0] if module_name else ""
        if not source_root.is_dir():
            # An installed wheel has no src/ folder. Its packages are already importable.
            if top_level and importlib.util.find_spec(top_level) is not None:
                return
            raise ExtensionLoadError(
                f"extension source layout invalid for '{manifest.name}': missing src/ directory"
            )

        candidates: list[Path] = [source_root]
        if top_level:
            for parent in (manifest_dir, *manifest_dir.parents):
                if parent.name == top_level and parent.parent not in candidates:
                    candidates.append(parent.parent)
                    break
                if (parent / top_level).is_dir() or (parent / f"{top_level}.py").is_file():
                    if parent not in candidates:
                        candidates.append(parent)
                    break

        for candidate in reversed(candidates + self._declared_import_roots(manifest, manifest_dir)):
            entry = str(candidate)
            if entry not in sys.path:
                sys.path.insert(0, entry)

    @staticmethod
    def _declared_import_roots(manifest: ExtensionManifest, manifest_dir: Path) -> list[Path]:
        roots: list[Path] = []
        for declared in manifest.import_paths:
            if Path(declared).is_absolute():
                raise ExtensionLoadError(f"import_paths for '{manifest.name}' must be relative: {declared}")
            root = (manifest_dir / declared).resolve()
            if not root.is_dir():
                raise ExtensionLoadError(
                    f"import_paths entry for '{manifest.name}' is not a directory: {declared}"
                )
            roots.append(root)
        return roots


load_extension = ExtensionLoader()
