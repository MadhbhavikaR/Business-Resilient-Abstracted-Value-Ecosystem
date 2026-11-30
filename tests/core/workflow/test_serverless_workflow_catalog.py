"""Tests for SDK-backed workflow catalog loading."""

from __future__ import annotations

from pathlib import Path

import pytest
from jsonschema.exceptions import ValidationError

from brave_core_sdk.workflow import ServerlessWorkflowCatalog


def _write_workflow(path: Path, workflow_id: str) -> None:
    path.write_text(
        "\n".join(
            [
                f"id: {workflow_id}",
                "name: Demo flow",
                "version: '1.0.0'",
                "specVersion: '0.8'",
                "timeouts:",
                "  workflowExecTimeout: PT5M",
                "metadata:",
                '  brave.inputs: \'{"developer":"Extension developer"}\'',
                "start: StepOne",
                "states:",
                "  - name: StepOne",
                "    type: operation",
                "    actions:",
                "      - functionRef:",
                "          refName: helloAction",
                "          arguments:",
                "            developer: ${ .inputs.developer }",
                "    end: true",
                "functions:",
                "  - name: helloAction",
                "    operation: brave://capability/hello.snippets.preview",
            ]
        ),
        encoding="utf-8",
    )


def test_catalog_loads_valid_workflow_files(tmp_path: Path) -> None:
    _write_workflow(tmp_path / "sdk_onboarding.yaml", "sdk_onboarding")

    catalog = ServerlessWorkflowCatalog.load_from_directory(tmp_path)

    assert catalog.ids() == ("sdk_onboarding",)
    definition = catalog.get("sdk_onboarding")
    assert definition is not None
    assert definition.workflow_id == "sdk_onboarding"
    assert definition.default_inputs["developer"] == "Extension developer"


def test_catalog_rejects_duplicate_workflow_ids(tmp_path: Path) -> None:
    _write_workflow(tmp_path / "flow1.yaml", "duplicate")
    _write_workflow(tmp_path / "flow2.yaml", "duplicate")

    with pytest.raises(ValueError, match="duplicate workflow id 'duplicate'"):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)


def test_catalog_rejects_empty_directory(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="contains no YAML files"):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)


def test_catalog_validates_external_timeout_schema_reference(tmp_path: Path) -> None:
    workflow_path = tmp_path / "invalid_timeout.yaml"
    _write_workflow(workflow_path, "invalid_timeout")
    workflow_path.write_text(
        workflow_path.read_text(encoding="utf-8").replace(
            "workflowExecTimeout: PT5M",
            "workflowExecTimeout:\n    unexpected: true",
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValidationError):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)
