"""Resolve workflow inputs from arguments, stdin JSON, defaults, and prompts."""

from __future__ import annotations

from collections.abc import Mapping
import json
from typing import Any

from brave_core_sdk.workflow_input_error import WorkflowInputError
from brave_core_sdk.workflow_input_prompter import WorkflowInputPrompter

_SUPPORTED_TYPES = ("string", "integer", "number", "boolean")
_TRUE_TEXT = ("true", "yes", "1")
_FALSE_TEXT = ("false", "no", "0")


class WorkflowInputResolver:
    """Build the input mapping for one workflow run.

    The source order is fixed. An earlier source wins over a later one:

    1. ``supplied``: text values, for example ``key=value`` pairs.
    2. ``stdin_text``: a JSON object. It fills inputs that ``supplied`` did not set.
    3. Schema ``default`` values.
    4. ``prompter``: asked only for required inputs that are still missing.

    Any input still missing after these steps is an error. Unknown inputs,
    wrong types, and values outside ``enum`` are errors too.

    The schema is a JSON-Schema subset: ``properties`` (each with ``type`` of
    ``string``, ``integer``, ``number``, or ``boolean``, and optional
    ``default``, ``enum``, ``description``) and ``required`` (a list of names).
    """

    def resolve(
        self,
        schema: Mapping[str, Any],
        supplied: Mapping[str, str] | None = None,
        stdin_text: str | None = None,
        prompter: WorkflowInputPrompter | None = None,
        saved: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Resolve every input the schema declares.

        Precedence per input: ``supplied``, then ``stdin_text``, then ``saved``,
        then the schema default, then ``prompter``.

        Args:
            schema: The ``brave.inputSchema`` object. An empty mapping declares no inputs.
            supplied: Text values by input name, for example from ``key=value`` arguments.
            stdin_text: Raw JSON text for a JSON object. ``None`` means no stdin source.
            prompter: Asks for missing required inputs. ``None`` means do not ask.
            saved: Typed values reused from an earlier run. ``None`` means no saved source.

        Returns:
            Typed values for every input that has one.

        Raises:
            WorkflowInputError: When inputs are unknown, invalid, or still missing.
            ValueError: When the schema itself is malformed.

        """
        properties, required = self._read_schema(schema)
        problems: list[str] = []
        values: dict[str, Any] = {}
        rejected: set[str] = set()

        for name, raw in (supplied or {}).items():
            if name not in properties:
                problems.append(self._unknown_message(name, properties))
                continue
            value = self._from_text(name, properties[name], raw, problems)
            if value is not None:
                values[name] = value
            else:
                rejected.add(name)

        if stdin_text is not None:
            self._merge_stdin(stdin_text, properties, values, problems)

        if saved is not None:
            self._merge_mapping(saved, properties, values, problems)

        for name, spec in properties.items():
            if name not in values and "default" in spec:
                self._check_typed(name, spec, spec["default"], problems)
                values[name] = spec["default"]

        missing = [name for name in required if name not in values and name not in rejected]
        if missing and prompter is not None:
            for name in list(missing):
                answer = prompter.ask(name, properties[name])
                value = self._from_text(name, properties[name], answer, problems)
                if value is not None:
                    values[name] = value
                    missing.remove(name)

        if missing:
            problems.append(
                f"missing required input(s): {', '.join(missing)}. "
                "fix: pass each one as name=value, or pipe a JSON object on stdin"
            )
        if problems:
            raise WorkflowInputError(problems, tuple(missing))
        return values

    @staticmethod
    def _read_schema(schema: Mapping[str, Any]) -> tuple[dict[str, dict[str, Any]], list[str]]:
        raw_properties = schema.get("properties", {})
        if not isinstance(raw_properties, Mapping):
            raise ValueError("inputSchema.properties must be an object")
        properties: dict[str, dict[str, Any]] = {}
        for name, spec in raw_properties.items():
            if not isinstance(spec, Mapping):
                raise ValueError(f"inputSchema property {name!r} must be an object")
            kind = spec.get("type", "string")
            if kind not in _SUPPORTED_TYPES:
                raise ValueError(
                    f"inputSchema property {name!r} has unsupported type {kind!r}. "
                    f"fix: use one of {', '.join(_SUPPORTED_TYPES)}"
                )
            properties[str(name)] = {**spec, "type": kind}
        required = schema.get("required", [])
        if not isinstance(required, list) or not all(isinstance(item, str) for item in required):
            raise ValueError("inputSchema.required must be a list of input names")
        unknown_required = [name for name in required if name not in properties]
        if unknown_required:
            raise ValueError(f"inputSchema.required names unknown input(s): {', '.join(unknown_required)}")
        return properties, list(required)

    @staticmethod
    def _unknown_message(name: str, properties: Mapping[str, Any]) -> str:
        allowed = ", ".join(sorted(properties)) or "none"
        return f"unknown input {name!r}. fix: use one of: {allowed}"

    def _merge_stdin(
        self,
        stdin_text: str,
        properties: Mapping[str, dict[str, Any]],
        values: dict[str, Any],
        problems: list[str],
    ) -> None:
        try:
            parsed = json.loads(stdin_text) if stdin_text.strip() else {}
        except json.JSONDecodeError as error:
            problems.append(f"stdin is not valid JSON: {error}. fix: pipe a JSON object")
            return
        if not isinstance(parsed, dict):
            problems.append("stdin must be a JSON object. fix: wrap the values in { }")
            return
        self._merge_mapping(parsed, properties, values, problems)

    def _merge_mapping(
        self,
        parsed: Mapping[str, Any],
        properties: Mapping[str, dict[str, Any]],
        values: dict[str, Any],
        problems: list[str],
    ) -> None:
        for name, value in parsed.items():
            if name in values:
                continue
            if name not in properties:
                problems.append(self._unknown_message(name, properties))
                continue
            if self._check_typed(name, properties[name], value, problems):
                values[name] = value

    def _from_text(
        self,
        name: str,
        spec: Mapping[str, Any],
        raw: str,
        problems: list[str],
    ) -> Any | None:
        kind = spec["type"]
        text = str(raw).strip()
        if kind == "string":
            value: Any = text
        elif kind == "integer":
            value = self._parse_number(name, text, int, "an integer", problems)
        elif kind == "number":
            value = self._parse_number(name, text, float, "a number", problems)
        else:
            value = self._parse_boolean(name, text, problems)
        if value is None:
            return None
        if self._check_typed(name, spec, value, problems):
            return value
        return None

    @staticmethod
    def _parse_number(
        name: str,
        text: str,
        convert: type,
        label: str,
        problems: list[str],
    ) -> int | float | None:
        try:
            return convert(text)
        except ValueError:
            problems.append(f"input {name!r} must be {label}, got {text!r}")
            return None

    @staticmethod
    def _parse_boolean(name: str, text: str, problems: list[str]) -> bool | None:
        lowered = text.lower()
        if lowered in _TRUE_TEXT:
            return True
        if lowered in _FALSE_TEXT:
            return False
        problems.append(f"input {name!r} must be true or false, got {text!r}")
        return None

    @staticmethod
    def _check_typed(
        name: str,
        spec: Mapping[str, Any],
        value: Any,
        problems: list[str],
    ) -> bool:
        kind = spec["type"]
        if kind == "boolean":
            valid = isinstance(value, bool)
        elif kind == "integer":
            valid = isinstance(value, int) and not isinstance(value, bool)
        elif kind == "number":
            valid = isinstance(value, (int, float)) and not isinstance(value, bool)
        else:
            valid = isinstance(value, str)
        if not valid:
            problems.append(f"input {name!r} must be a {kind}, got {value!r}")
            return False
        allowed = spec.get("enum")
        if allowed is not None and value not in allowed:
            problems.append(
                f"input {name!r} has invalid value {value!r}. "
                f"fix: use one of {', '.join(str(item) for item in allowed)}"
            )
            return False
        return True
