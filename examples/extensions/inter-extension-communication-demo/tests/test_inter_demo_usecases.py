"""Tests for the inter-extension communication demo use case catalog."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator
from brave_examples.usecases.usecase_accordion_builder import UseCaseAccordionBuilder

_CATALOG_PATH = (
    Path(__file__).resolve().parents[4]
    / "examples"
    / "extensions"
    / "inter-extension-communication-demo"
    / "src"
    / "inter_extension_communication_demo"
    / "inter_demo_screen"
    / "inter_demo_usecase_catalog.py"
)


def _load_catalog_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("inter_demo_usecase_catalog", _CATALOG_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_catalog_provides_unique_usecase_keys() -> None:
    catalog = _load_catalog_module().InterDemoUseCaseCatalog()

    keys = [usecase.key for usecase in catalog.usecases()]

    assert len(keys) == len(set(keys))
    assert len(keys) >= 3


def test_catalog_covers_validation_usecases() -> None:
    catalog = _load_catalog_module().InterDemoUseCaseCatalog()
    bsml = " ".join(usecase.bsml for usecase in catalog.usecases())

    assert 'pattern="' in bsml
    assert 'minlength="3"' in bsml
    assert "required" in bsml
    assert "<dropdown" in bsml


def test_catalog_screen_passes_bsml_schema_validation() -> None:
    catalog = _load_catalog_module().InterDemoUseCaseCatalog()
    markup = UseCaseAccordionBuilder().markup(catalog.usecases())
    validator = BsmlSchemaValidator(create_default_registry())

    validator.validate_document(markup, source="inter-demo-usecases")


def test_catalog_first_usecase_is_the_only_expanded_item() -> None:
    catalog = _load_catalog_module().InterDemoUseCaseCatalog()
    markup = UseCaseAccordionBuilder().markup(catalog.usecases())

    assert markup.count('collapsed="false"') == 1
