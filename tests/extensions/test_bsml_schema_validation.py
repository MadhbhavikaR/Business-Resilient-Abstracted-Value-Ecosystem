"""Packaging-time BSML schema validation coverage for extension assets."""

from __future__ import annotations

from pathlib import Path

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator


def test_extension_bsml_files_match_supported_schema() -> None:
    root = Path(__file__).resolve().parents[2]
    extension_roots = [root / "extensions", root / "examples" / "extensions"]
    validator = BsmlSchemaValidator(create_default_registry())

    bsml_files: list[Path] = []
    for extension_root in extension_roots:
        if not extension_root.is_dir():
            continue
        bsml_files.extend(sorted(extension_root.rglob("*.bsml")))

    assert bsml_files, "expected extension BSML assets to validate"
    for bsml_file in bsml_files:
        markup = bsml_file.read_text(encoding="utf-8")
        source = bsml_file.relative_to(root).as_posix()
        validator.validate_document(markup, source=source)


def test_screen_component_bsml_files_match_runtime_schema() -> None:
    root = Path(__file__).resolve().parents[2]
    validator = BsmlSchemaValidator(create_default_registry())
    component_root = root / "src" / "brave_tui_sdk" / "screen_components"
    bsml_files = sorted(component_root.rglob("*.bsml"))

    assert bsml_files, "expected screen component BSML assets to validate"
    for bsml_file in bsml_files:
        markup = bsml_file.read_text(encoding="utf-8")
        source = bsml_file.relative_to(root).as_posix()
        validator.validate_runtime_document(markup, source=source)
