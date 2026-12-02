"""Tests for SDK v2-backed workflow catalog loading."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave_core_sdk.workflow import ServerlessWorkflowCatalog


def _write_workflow(path: Path, workflow_id: str) -> None:
    path.write_text(
        f"""document:
  dsl: "1.0.0"
  namespace: brave
  name: {workflow_id}
  version: "1.0.0"
  metadata:
    brave.inputs: '{{"developer":"Extension developer"}}'
do:
  - hello:
      call: brave://capability/hello.snippets.preview
      with:
        developer: "${{ .inputs.developer }}"
      output:
        as: "${{ .steps.hello }}"
""",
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
    assert definition.raw_document["do"][0]["hello"]["call"] == "brave://capability/hello.snippets.preview"


def test_catalog_rejects_duplicate_workflow_ids(tmp_path: Path) -> None:
    _write_workflow(tmp_path / "flow1.yaml", "duplicate")
    _write_workflow(tmp_path / "flow2.yaml", "duplicate")

    with pytest.raises(ValueError, match="duplicate workflow id 'duplicate'"):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)


def test_catalog_rejects_empty_directory(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="contains no YAML files"):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)


def test_catalog_accepts_standard_http_call_tasks(tmp_path: Path) -> None:
    (tmp_path / "http.yaml").write_text(
        """document:
  dsl: "1.0.0"
  namespace: brave
  name: http_task
  version: "1.0.0"
do:
  - request:
      call: http
      with:
        method: get
        endpoint: https://example.com
""",
        encoding="utf-8",
    )

    catalog = ServerlessWorkflowCatalog.load_from_directory(tmp_path)

    assert catalog.ids() == ("http_task",)
    definition = catalog.get("http_task")
    assert definition is not None
    assert definition.raw_document["do"][0]["request"]["call"] == "http"


def test_catalog_rejects_non_v1_document_dsl(tmp_path: Path) -> None:
    _write_workflow(tmp_path / "wrong_version.yaml", "wrong_version")
    workflow_path = tmp_path / "wrong_version.yaml"
    workflow_path.write_text(
        workflow_path.read_text(encoding="utf-8").replace('dsl: "1.0.0"', 'dsl: "0.8"'),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="must use document.dsl '1.0.0'"):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)



def test_catalog_rejects_duplicate_yaml_mapping_keys(tmp_path: Path) -> None:
    workflow_path = tmp_path / "duplicate_key.yaml"
    workflow_path.write_text(
        """document:
  dsl: "1.0.0"
  dsl: "1.0.0"
  namespace: brave
  name: duplicate_key
  version: "1.0.0"
do:
  - hello:
      call: brave://capability/hello:run
      with: {}
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicate key 'dsl'"):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)


def test_catalog_rejects_schema_invalid_task_definition(tmp_path: Path) -> None:
    workflow_path = tmp_path / "invalid_task.yaml"
    workflow_path.write_text(
        """document:
  dsl: "1.0.0"
  namespace: brave
  name: invalid_task
  version: "1.0.0"
do:
  - invalid:
      notAStandardTask: {}
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="does not conform to Serverless Workflow 1.0.0"):
        ServerlessWorkflowCatalog.load_from_directory(tmp_path)
