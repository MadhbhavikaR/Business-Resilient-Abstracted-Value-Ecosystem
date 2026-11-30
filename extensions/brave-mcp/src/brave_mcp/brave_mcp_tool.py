"""One MCP tool that runs one headless BRAVE command."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from brave_core_sdk import CliCommand, CliParameter


@dataclass(frozen=True)
class BraveMcpTool:
    """Pair an MCP tool name with the command it runs.

    Attributes:
        name: MCP tool name. The command name with ``:`` replaced by ``-``.
        command: The headless command that the tool runs.
        extension_name: Name of the extension that declared the command.
    """

    name: str
    command: CliCommand
    extension_name: str

    def input_schema(self) -> dict[str, object]:
        """Return the JSON schema of the tool arguments, one string per input."""
        properties: dict[str, object] = {
            parameter.name: self._property_schema(parameter) for parameter in self.command.parameters
        }
        required = [parameter.name for parameter in self.command.parameters if parameter.required]
        return {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        }

    def to_inputs(self, arguments: Mapping[str, object]) -> dict[str, str]:
        """Convert MCP arguments to the ``key=value`` strings that a command takes.

        Raises:
            ValueError: When a value is not a string, number, or boolean.
        """
        inputs: dict[str, str] = {}
        for key, value in arguments.items():
            if isinstance(value, bool):
                inputs[key] = "true" if value else "false"
            elif isinstance(value, (str, int, float)):
                inputs[key] = str(value)
            else:
                raise ValueError(
                    f"invalid argument {key!r} for tool {self.name}: {type(value).__name__}. "
                    f"fix: pass a string, number, or boolean"
                )
        return inputs

    @staticmethod
    def _property_schema(parameter: CliParameter) -> dict[str, object]:
        schema: dict[str, object] = {"type": "string", "description": parameter.description}
        if parameter.choices is not None:
            schema["enum"] = list(parameter.choices)
        return schema
