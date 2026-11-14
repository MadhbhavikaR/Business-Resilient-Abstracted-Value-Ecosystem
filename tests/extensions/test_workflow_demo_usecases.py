"""Tests for the workflow DSL demo use case catalog."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator
from brave_examples.usecases.usecase_accordion_builder import UseCaseAccordionBuilder

_CATALOG_PATH = (
    Path(__file__).resolve().parents[2]
    / "examples"
    / "extensions"
    / "workflow-dsl-demo"
    / "src"
    / "workflow_dsl_demo"
    / "workflow_screen"
    / "workflow_usecase_catalog.py"
)


def _load_catalog_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("workflow_usecase_catalog", _CATALOG_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_catalog_provides_unique_usecase_keys() -> None:
    catalog = _load_catalog_module().WorkflowDemoUseCaseCatalog()

    keys = [usecase.key for usecase in catalog.usecases()]

    assert len(keys) == len(set(keys))
    assert len(keys) >= 3


def test_catalog_covers_required_pattern_choice_and_length_checks() -> None:
    catalog = _load_catalog_module().WorkflowDemoUseCaseCatalog()
    bsml = " ".join(usecase.bsml for usecase in catalog.usecases())

    assert 'pattern="' in bsml
    assert "required" in bsml
    assert "<dropdown" in bsml
    assert 'minlength="10"' in bsml


def test_catalog_screen_passes_bsml_schema_validation() -> None:
    catalog = _load_catalog_module().WorkflowDemoUseCaseCatalog()
    markup = UseCaseAccordionBuilder().markup(catalog.usecases())
    validator = BsmlSchemaValidator(create_default_registry())

    validator.validate_document(markup, source="workflow-demo-usecases")
