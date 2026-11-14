"""Tests for the manifest schema rule on the dependencies field."""

from __future__ import annotations

import pytest

from brave_core_sdk.extension_cli.manifest_schema_checker import ManifestSchemaChecker


def _check(dependencies: object) -> list[str]:
    document = {
        "name": "my-extension",
        "version": "1.0.0",
        "entry_point": "my_extension.extension:MyExtension",
        "dependencies": dependencies,
    }
    return [
        item.field
        for item in ManifestSchemaChecker().check(document, "extension.yaml")
        if item.field.startswith("dependencies")
    ]


@pytest.mark.parametrize(
    "value",
    [
        ["auth==1.0"],
        ["auth==1.0.2"],
        ["http-client==2.10"],
        [{"name": "auth", "version": "1.0"}],
        [{"name": "auth", "version": "1.0.2", "source": "local:../auth"}],
    ],
)
def test_accepted_dependency_forms(value: list[object]) -> None:
    assert _check(value) == []


@pytest.mark.parametrize(
    "value",
    [
        ["openpyxl"],
        ["openpyxl>=3.1"],
        ["openpyxl~=3.1"],
        ["auth==1.0rc1"],
        ["auth==1"],
        ["auth==1.0.0.0"],
        ["auth == 1.0"],
        [" auth==1.0"],
        [{"name": "auth", "version": "==1.0"}],
        [{"name": "auth"}],
        [{"name": "auth", "version": "1.0", "extra": True}],
    ],
)
def test_rejected_dependency_forms(value: list[object]) -> None:
    assert _check(value) == ["dependencies.0"]


def test_rejection_message_points_to_pyproject() -> None:
    document = {
        "name": "my-extension",
        "version": "1.0.0",
        "entry_point": "my_extension.extension:MyExtension",
        "dependencies": ["openpyxl"],
    }

    diagnostics = ManifestSchemaChecker().check(document, "extension.yaml")

    assert "pyproject.toml" in diagnostics[0].fix
