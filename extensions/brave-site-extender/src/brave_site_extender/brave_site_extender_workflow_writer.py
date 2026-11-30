"""Write the replay workflow of a generated extension."""

from __future__ import annotations

import json
from typing import Any

import yaml

from brave_site_extender.brave_site_extender_generated_extension import GeneratedExtension


class WorkflowWriter:
    """Build the replay flow. It calls each captured operation in capture order."""

    @staticmethod
    def build(extension: GeneratedExtension) -> dict[str, Any]:
        """Return the workflow mapping."""
        states: list[dict[str, Any]] = []
        inputs: dict[str, dict[str, str]] = {}
        required: list[str] = []
        for index, op in enumerate(extension.operations):
            state_name = f"step_{index + 1}_{op.name}"
            arguments: dict[str, str] = {"command": f"{extension.name}:{op.name}"}
            step_inputs: dict[str, str] = {}
            for parameter in (*op.path_params, *(arg for arg, _ in op.query_params)):
                input_name = extension.input_name(op, parameter)
                step_inputs[parameter] = f"${{ .inputs.{input_name} }}"
                inputs[input_name] = {
                    "type": "string",
                    "description": f"{op.method} {op.path_template}: {parameter}",
                }
                if parameter in op.path_params:
                    required.append(input_name)
            if step_inputs:
                arguments["arguments"] = step_inputs  # type: ignore[assignment]
            next_state = states_next(index, extension)
            state: dict[str, Any] = {
                "name": state_name,
                "type": "operation",
                "actions": [{"functionRef": {"refName": "brave_command", "arguments": arguments}}],
            }
            if next_state:
                state["transition"] = next_state
            else:
                state["end"] = True
            states.append(state)
        schema = {"type": "object", "properties": inputs, "required": required}
        return {
            "id": f"{extension.name}-replay-flow",
            "name": f"{extension.name} replay flow",
            "version": "0.1.0",
            "specVersion": "0.8",
            "description": f"Replay the captured API calls of {extension.name} in capture order.",
            "metadata": {
                "brave.inputs": json.dumps({name: "" for name in inputs}),
                "brave.inputSchema": json.dumps(schema),
            },
            "start": states[0]["name"] if states else "",
            "states": states,
            "functions": [{"name": "brave_command", "operation": "brave://command"}],
        }

    @staticmethod
    def dump(extension: GeneratedExtension) -> str:
        """Return the workflow as YAML text."""
        return yaml.safe_dump(WorkflowWriter.build(extension), sort_keys=False, allow_unicode=True)


def states_next(index: int, extension: GeneratedExtension) -> str | None:
    """Return the name of the next state, or ``None`` for the last state."""
    if index + 1 >= len(extension.operations):
        return None
    following = extension.operations[index + 1]
    return f"step_{index + 2}_{following.name}"
