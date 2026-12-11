"""Tests for ServerlessWorkflowDefinition document metadata parsing."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition


def _definition(metadata: dict[str, object]) -> ServerlessWorkflowDefinition:
    workflow = SimpleNamespace(document=SimpleNamespace(metadata=metadata))
    return ServerlessWorkflowDefinition(
        workflow_id="demo",
        workflow=workflow,  # type: ignore[arg-type]
        source_path=Path("demo.yaml"),
    )


def test_input_schema_is_parsed_from_document_metadata():
    definition = _definition({"brave.inputSchema": '{"properties": {"a": {"type": "string"}}}'})
    assert definition.input_schema == {"properties": {"a": {"type": "string"}}}


def test_absent_input_schema_is_empty():
    assert _definition({}).input_schema == {}


def test_invalid_input_schema_json_is_an_error_naming_the_workflow():
    with pytest.raises(ValueError, match="workflow 'demo': brave.inputSchema is not valid JSON"):
        _ = _definition({"brave.inputSchema": "{bad"}).input_schema


def test_input_schema_that_is_not_an_object_is_an_error():
    with pytest.raises(ValueError, match="must be an object"):
        _ = _definition({"brave.inputSchema": "[1]"}).input_schema


def test_absent_default_inputs_is_empty():
    assert _definition({}).default_inputs == {}


def test_invalid_default_inputs_json_is_an_error_naming_the_workflow():
    with pytest.raises(ValueError, match="brave.inputs is not valid JSON"):
        _ = _definition({"brave.inputs": "{bad"}).default_inputs


def test_default_inputs_that_is_not_an_object_is_an_error():
    with pytest.raises(ValueError, match="brave.inputs must be an object"):
        _ = _definition({"brave.inputs": "[1]"}).default_inputs
