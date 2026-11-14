from __future__ import annotations

import shlex
from typing import Any


class WorkflowFunctionDispatcher:
    """Dispatches workflow function operations into BRAVE capabilities/commands."""

    def __init__(self, sdk: object, app: object) -> None:
        self._sdk = sdk
        self._app = app

    def execute(self, operation: str, arguments: dict[str, Any], state_name: str) -> dict[str, Any]:
        if operation.startswith("brave://capability/"):
            capability = operation.removeprefix("brave://capability/").strip()
            return self._invoke_capability(capability=capability, arguments=arguments, state_name=state_name)
        if operation == "brave://command":
            command_text = str(arguments.get("command", "")).strip()
            if not command_text:
                raise ValueError(f"state '{state_name}' command operation requires 'command' argument")
            return self._invoke_command(command_text=command_text, state_name=state_name, payload=arguments)
        raise ValueError(f"state '{state_name}' uses unsupported operation '{operation}'")

    def _invoke_capability(
        self,
        capability: str,
        arguments: dict[str, Any],
        state_name: str,
    ) -> dict[str, Any]:
        response = self._sdk.capabilities.invoke(capability, arguments)
        if not isinstance(response, dict):
            raise TypeError(f"state '{state_name}' capability '{capability}' returned non-object response")
        return response

    def _invoke_command(
        self,
        command_text: str,
        state_name: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        registry = getattr(self._app, "command_registry", None)
        if registry is None:
            raise RuntimeError("command registry unavailable in current app")
        parts = shlex.split(command_text)
        if not parts:
            raise ValueError(f"state '{state_name}' command text is empty")
        command = parts[0]
        args = parts[1:]
        result = registry.execute(command=command, app=self._app, args=args, locked_mode=False)
        return {
            "command": command,
            "args": args,
            "message": str(result or ""),
            "pipe": payload.get("pipe"),
        }
