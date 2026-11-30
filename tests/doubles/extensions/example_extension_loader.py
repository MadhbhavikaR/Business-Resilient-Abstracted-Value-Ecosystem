"""Load example extension classes from their source folders for tests."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def load_example_extension_class(extension_dir: str, module_file: str, class_name: str):
    src_dir = REPO / "examples" / "extensions" / extension_dir / "src"
    module_path = src_dir / module_file
    module_name = extension_dir.replace("-", "_")
    spec = importlib.util.spec_from_file_location(f"{module_name}_module", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load extension module: {module_path}")
    module = importlib.util.module_from_spec(spec)
    inserted = False
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
        inserted = True
    try:
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
        if inserted:
            sys.path.remove(str(src_dir))
    return getattr(module, class_name)
