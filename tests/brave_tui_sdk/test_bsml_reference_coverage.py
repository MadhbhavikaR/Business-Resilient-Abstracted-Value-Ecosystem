"""Keep the BSML component reference in sync with the built-in registry."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator

_BSML_DOC = Path(__file__).resolve().parents[2] / "docs" / "bsml" / "components.md"
_XML_BLOCK = re.compile(r"```xml\n(.*?)```", re.DOTALL)


def _doc_text() -> str:
    return _BSML_DOC.read_text(encoding="utf-8")


def test_every_registered_tag_is_documented() -> None:
    text = _doc_text()
    missing = sorted(tag for tag in create_default_registry().tags() if f"`{tag}`" not in text)
    assert missing == [], f"tags missing from docs/bsml/components.md: {missing}"


@pytest.mark.parametrize("example", _XML_BLOCK.findall(_doc_text()))
def test_bsml_reference_examples_validate(example: str) -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    validator.validate_document(f'<section id="root">{example}</section>', source="bsml/components.md")
