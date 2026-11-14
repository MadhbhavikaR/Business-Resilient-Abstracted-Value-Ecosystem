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
    <dropdown id="env">
      <dropdown-option value="int">INT</dropdown-option>
    </dropdown>
  </form>
</section>
"""
    validator.validate_document(markup, source="valid.bsml")


def test_bsml_schema_validator_accepts_html_anchor_and_details() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    markup = """
<section id="shell">
  <a id="docs-link" href="https://example.org/docs">Docs</a>
  <details id="details-panel" open="true">
    <summary>More</summary>
    <p>Details body</p>
  </details>
</section>
"""
    validator.validate_document(markup, source="html-subset.bsml")


def test_bsml_schema_validator_accepts_dropdown_alias_markup() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    markup = """
<section id="shell">
  <form>
    <dropdown id="region">
      <dropdown-option value="us">US</dropdown-option>
      <dropdown-option value="eu" selected="true">EU</dropdown-option>
    </dropdown>
  </form>
</section>
"""
    validator.validate_document(markup, source="dropdown.bsml")


def test_bsml_schema_validator_rejects_masked_input_tag() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="document failed runtime and screen BSML schemas"):
        validator.validate_document(
            "<section><masked-input id='m1' mask='####' /></section>",
            source="masked-input.bsml",
        )


def test_bsml_schema_validator_accepts_password_input_type() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    validator.validate_document(
        "<section><input id='secret' type='password' /></section>",
        source="password-input.bsml",
    )


def test_bsml_schema_validator_accepts_data_attributes() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    validator.validate_document(
        "<screen id='s1'><section id='cfg' data-key-dismiss='escape'></section></screen>",
        source="data-attrs.bsml",
    )


def test_bsml_schema_validator_rejects_invalid_xml() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="document failed runtime and screen BSML schemas"):
        validator.validate_document("<section><h1>broken</section>", source="broken.bsml")


def test_bsml_schema_validator_rejects_removed_select_tag() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError):
        validator.validate_document(
            "<section><select id='x'><option value='x'>X</option></select></section>",
            source="removed-select.bsml",
        )


def test_bsml_schema_validator_rejects_invalid_dropdown_parent_child() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="<dropdown-option> must be a direct child"):
        validator.validate_document(
            "<section><dropdown-option value='x'>X</dropdown-option></section>",
            source="bad-dropdown.bsml",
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


def test_bsml_schema_validator_applies_component_level_schema_contracts() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    with pytest.raises(MarkupError, match="component schema validation failed"):
        validator.validate_document(
            "<section><textarea id='notes' required='yes'></textarea></section>",
            source="invalid-component-schema.bsml",
        )
