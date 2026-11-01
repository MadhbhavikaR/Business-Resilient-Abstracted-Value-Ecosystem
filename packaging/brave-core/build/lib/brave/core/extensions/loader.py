"""Loading of extension entry points into contract instances."""

from __future__ import annotations

import importlib
import logging
import sys

from brave.core.exceptions.extension_load_error import ExtensionLoadError
from brave.core.extensions.contract import ExtensionContract
from brave.core.extensions.manifest import ExtensionManifest

log = logging.getLogger(__name__)


def load_extension(manifest: ExtensionManifest) -> ExtensionContract:
    """Instantiate the extension declared by a manifest.

    ``entry_point`` must be a dotted "module:attribute" path. The attribute
    may be a class, which is instantiated without arguments, or any other
    zero-argument callable; the result must be an instance of
    ExtensionContract whose name matches the manifest. Raises
    ExtensionLoadError for malformed entry points, import failures,
    non-contract results, or name mismatches.
    """
    if ":" not in manifest.entry_point:
        raise ExtensionLoadError(
            f"entry_point '{manifest.entry_point}' must be a dotted 'module:attribute' path"
        )
    module_name, _, attribute = manifest.entry_point.partition(":")
    _ensure_importable(manifest)
    try:
        module = importlib.import_module(module_name)
    except ImportError as exc:
        raise ExtensionLoadError(
            f"cannot import entry point module '{module_name}': {exc}"
        ) from exc
    try:
        target = getattr(module, attribute)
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
    log.debug("loaded extension '%s' from entry point '%s'", manifest.name, manifest.entry_point)
    return instance


def _ensure_importable(manifest: ExtensionManifest) -> None:
    """Put extension source roots on sys.path so plugin modules import without install."""
    if manifest.source_path is None:
        return

    manifest_dir = manifest.source_path.parent.resolve()
    source_root = manifest_dir / "src"
    if not source_root.is_dir():
        raise ExtensionLoadError(
            f"extension source layout invalid for '{manifest.name}': missing src/ directory"
        )
    candidates = [source_root]

    module_name = manifest.entry_point.partition(":")[0].strip()
    top_level = module_name.split(".", 1)[0] if module_name else ""
    if top_level:
        for parent in (manifest_dir, *manifest_dir.parents):
            if parent.name == top_level and parent.parent not in candidates:
                candidates.append(parent.parent)
                break
            if (parent / top_level).is_dir() or (parent / f"{top_level}.py").is_file():
                if parent not in candidates:
                    candidates.append(parent)
                break

    for candidate in reversed(candidates):
        entry = str(candidate)
        if entry not in sys.path:
            sys.path.insert(0, entry)
