"""Tests for BSML schema validation in the TUI SDK."""

from __future__ import annotations

import pytest

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator
from brave_tui_sdk.parser.markup_error import MarkupError


def test_bsml_schema_validator_accepts_valid_markup() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    markup = """
<section id="shell">
  <h1>Title</h1>
  <form>
    <input id="username" type="text" placeholder="User" />
    <select id="env">
      <option value="int">INT</option>
    </select>
  </form>
</section>
"""
    validator.validate_document(markup, source="valid.bsml")


def test_bsml_schema_validator_rejects_invalid_xml() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="document failed runtime and screen BSML schemas"):
        validator.validate_document("<section><h1>broken</section>", source="broken.bsml")


def test_bsml_schema_validator_rejects_invalid_parent_child() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="<option> must be a direct child"):
        validator.validate_document(
            "<section><option value='x'>X</option></section>",
            source="bad.bsml",
        )


def test_bsml_schema_validator_emits_xsd_for_supported_tags() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    schema = validator.schema_xsd()
    assert "<xs:schema" in schema
    assert '<xs:element name="input"' in schema
    assert '<xs:element name="calendar-picker"' in schema


def test_bsml_schema_validator_rejects_invalid_boolean_value() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="attribute 'required' must be one of"):
        validator.validate_document(
            "<section><input id='name' required='maybe' /></section>",
            source="invalid-bool.bsml",
        )


def test_bsml_schema_validator_rejects_invalid_enum_value() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="attribute 'type' must be one of"):
        validator.validate_document(
            "<section><input id='name' type='email' /></section>",
            source="invalid-enum.bsml",
        )


def test_bsml_schema_validator_rejects_invalid_calendar_month() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="month must use YYYY-MM format"):
        validator.validate_document(
            "<section><calendar-picker id='due' month='2026-13' /></section>",
            source="invalid-month.bsml",
        )


def test_bsml_schema_validator_rejects_event_without_id() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="elements with events must declare an 'id' attribute"):
        validator.validate_document(
            "<section><input onchange='save' /></section>",
            source="invalid-event-id.bsml",
        )
