"""Tests for the SDK use case accordion builder."""

from __future__ import annotations

from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator
from brave_examples.usecases.usecase_accordion_builder import UseCaseAccordionBuilder
from brave_examples.usecases.usecase_descriptor import UseCaseDescriptor


def _usecase(key: str, bsml: str = '<input id="field" />') -> UseCaseDescriptor:
    return UseCaseDescriptor(
        key=key,
        title=f"Title {key}",
        description=f"Description {key}",
        bsml=bsml,
        tcss="#field { border: round $primary; }",
        python_logic="def build(): pass",
        usage="/demo:command",
    )


def test_only_first_accordion_item_starts_expanded() -> None:
    markup = UseCaseAccordionBuilder().markup([_usecase("a"), _usecase("b"), _usecase("c")])

    assert 'id="uc-a" title="Title a" collapsed="false"' in markup
    assert 'id="uc-b" title="Title b" collapsed="true"' in markup
    assert 'id="uc-c" title="Title c" collapsed="true"' in markup


def test_live_form_and_source_tabs_are_rendered_per_usecase() -> None:
    markup = UseCaseAccordionBuilder().markup([_usecase("a")])

    assert '<form id="uc-a-form">' in markup
    assert "-validate" not in markup
    assert '<tab label="TCSS">' in markup
    assert '<tab label="Screen py">' in markup
    assert '<tab label="BSML">' in markup
    assert '<tab label="Usage">' in markup


def test_source_text_is_escaped_inside_tabs() -> None:
    usecase = _usecase("a", bsml='<input id="field" />')

    markup = UseCaseAccordionBuilder().markup([usecase])

    assert "&lt;input id=&quot;field&quot; /&gt;" in markup


def test_layout_wraps_markup_as_bsml_node() -> None:
    layout = UseCaseAccordionBuilder().layout([_usecase("a")])

    assert layout["type"] == "bsml"
    assert str(layout["value"]).startswith('<accordion id="usecases">')


def test_description_is_hidden_by_default() -> None:
    markup = UseCaseAccordionBuilder().markup([_usecase("a")])

    assert "Description a" not in markup
    assert 'id="uc-a-description"' not in markup


def test_description_is_rendered_above_the_live_form_when_enabled() -> None:
    markup = UseCaseAccordionBuilder(show_description=True).markup([_usecase("a")])

    assert '<form id="uc-a-form"><p id="uc-a-description">Description a</p>' in markup


def test_generated_markup_passes_bsml_schema_validation() -> None:
    usecases = [
        _usecase("pattern", bsml='<input id="code" pattern="^[a-z]{3}$" required />'),
        _usecase("plain"),
    ]
    validator = BsmlSchemaValidator(create_default_registry())

    validator.validate_document(UseCaseAccordionBuilder().markup(usecases), source="usecases")
