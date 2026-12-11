"""SDK-backed catalog with normative Serverless Workflow 1.0 validation."""

from __future__ import annotations

from collections.abc import Iterable
from importlib.resources import files
from pathlib import Path
import re
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from serverlessworkflow.sdk.workflow import Workflow

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition

_SCHEMA_RESOURCE = "serverless-workflow-1.0.0.yaml"


class _WorkflowYamlLoader(yaml.SafeLoader):
    """YAML 1.2-compatible safe loader that rejects duplicate mapping keys."""


_WorkflowYamlLoader.yaml_implicit_resolvers = {
    initial: [(tag, pattern) for tag, pattern in resolvers if tag != "tag:yaml.org,2002:bool"]
    for initial, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
_WorkflowYamlLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|false)$", re.IGNORECASE),
    list("tTfF"),
)


def _construct_unique_mapping(
    loader: _WorkflowYamlLoader, node: yaml.MappingNode, deep: bool = False
) -> dict[Any, Any]:
    """Construct a mapping while rejecting duplicate keys."""
    loader.flatten_mapping(node)
    result: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in result
        except TypeError as error:
            raise yaml.constructor.ConstructorError(
                "while constructing a workflow mapping",
                node.start_mark,
                "found an unhashable mapping key",
                key_node.start_mark,
            ) from error
        if duplicate:
            raise yaml.constructor.ConstructorError(
                "while constructing a workflow mapping",
                node.start_mark,
                f"found duplicate key {key!r}",
                key_node.start_mark,
            )
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


_WorkflowYamlLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


class ServerlessWorkflowCatalog:
    """Loads and indexes Serverless Workflow 1.0 definitions.

    The normative schema is applied before SDK model construction. BRAVE does
    not narrow the standard task vocabulary or call targets at catalog time.
    Runtime-specific integrations are resolved by the execution engine.
    """

    def __init__(self, definitions: dict[str, ServerlessWorkflowDefinition]) -> None:
        """Index parsed definitions by their document name."""
        self._definitions = dict(definitions)

    @classmethod
    def load_from_directory(cls, directory: Path) -> "ServerlessWorkflowCatalog":
        """Load all YAML workflow files in a directory."""
        if not directory.exists() or not directory.is_dir():
            raise ValueError(f"workflow directory does not exist: {directory}")
        paths = sorted([*directory.glob("*.yaml"), *directory.glob("*.yml")])
        if not paths:
            raise ValueError(f"workflow directory contains no YAML files: {directory}")
        return cls.load_from_files(paths)

    @classmethod
    def load_from_files(cls, paths: Iterable[Path]) -> "ServerlessWorkflowCatalog":
        """Validate, parse, and index Specification 1.0.0 workflow files."""
        validator = cls._build_validator()
        definitions: dict[str, ServerlessWorkflowDefinition] = {}
        for path in paths:
            source = path.read_text(encoding="utf-8")
            try:
                raw: Any = yaml.load(source, Loader=_WorkflowYamlLoader)  # nosec B506: Loader derives from SafeLoader.
            except yaml.YAMLError as error:
                raise ValueError(f"invalid YAML in workflow file '{path.name}': {error}") from error

            document = raw.get("document") if isinstance(raw, dict) else None
            if (
                isinstance(document, dict)
                and isinstance(document.get("name"), str)
                and ":" in document["name"]
            ):
                raise ValueError(
                    f"workflow id '{document['name']}' in '{path.name}' must not contain ':'. "
                    "fix: rename the id"
                )
            if isinstance(document, dict) and document.get("dsl") != "1.0.0":
                raise ValueError(
                    f"workflow file '{path.name}' must use document.dsl '1.0.0'; "
                    f"found {document.get('dsl')!r}"
                )

            errors = sorted(
                validator.iter_errors(raw),
                key=lambda error: (list(map(str, error.absolute_path)), error.message),
            )
            if errors:
                details = "; ".join(
                    f"{'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
                    for error in errors[:10]
                )
                remainder = len(errors) - 10
                if remainder > 0:
                    details += f"; and {remainder} more validation error(s)"
                raise ValueError(
                    f"workflow file '{path.name}' does not conform to Serverless Workflow 1.0.0: {details}"
                )

            document = raw["document"]
            workflow_id = document["name"]
            if workflow_id in definitions:
                raise ValueError(f"duplicate workflow id '{workflow_id}' in '{path.name}'")

            try:
                workflow = Workflow.from_yaml(source)
            except (TypeError, ValueError) as error:
                raise ValueError(f"unable to construct SDK workflow from '{path.name}': {error}") from error

            definitions[workflow_id] = ServerlessWorkflowDefinition(
                workflow_id=workflow_id,
                workflow=workflow,
                source_path=path,
                raw_document=raw,
            )
        return cls(definitions=definitions)

    @staticmethod
    def _build_validator() -> Draft202012Validator:
        """Build the official 1.0.0 JSON Schema validator from vendored YAML."""
        schema_path = files("brave_core_sdk").joinpath("schemas", _SCHEMA_RESOURCE)
        schema = yaml.safe_load(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema, format_checker=FormatChecker())

    def get(self, workflow_id: str) -> ServerlessWorkflowDefinition | None:
        """Return the definition for a workflow id, or None when unknown."""
        return self._definitions.get(workflow_id)

    def ids(self) -> tuple[str, ...]:
        """Return all workflow ids in sorted order."""
        return tuple(sorted(self._definitions))
