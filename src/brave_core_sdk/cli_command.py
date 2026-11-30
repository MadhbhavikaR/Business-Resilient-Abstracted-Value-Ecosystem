"""A command that an extension exposes on the ``brave exec`` command line."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from brave_core_sdk.cli_parameter import CliParameter
from brave_core_sdk.cli_result import CliResult

CliHandler = Callable[[dict[str, str]], CliResult]


@dataclass(frozen=True)
class CliCommand:
    """Declare one headless command for an extension.

    The ``name`` is the slash form without the leading slash, for example
    ``contracts:get``. The same name works in the TUI as ``/contracts:get``
    and on the CLI as ``brave exec contracts:get``.

    Attributes:
        name: Command name, ``<group>:<verb>`` or a single word.
        summary: One line shown in ``brave exec --list``.
        handler: Receives the resolved ``key=value`` inputs and returns a result.
        parameters: Inputs the command accepts, in display order.

    """

    name: str
    summary: str
    handler: CliHandler = field(compare=False)
    parameters: tuple[CliParameter, ...] = ()

    def __post_init__(self) -> None:
        """Validate the command name."""
        if not self.name.strip() or "/" in self.name or " " in self.name:
            raise ValueError(f"invalid CLI command name: {self.name!r}")
        if not self.summary.strip():
            raise ValueError(f"CLI command {self.name!r} needs a summary")
        seen: set[str] = set()
        for parameter in self.parameters:
            if parameter.name in seen:
                raise ValueError(f"CLI command {self.name!r} repeats parameter {parameter.name!r}")
            seen.add(parameter.name)

    def resolve_inputs(self, supplied: dict[str, str]) -> dict[str, str]:
        """Apply defaults and check required, unknown, and allowed values.

        Every input path (argparse CLI, slash command, workflow) calls this
        before the handler runs.

        Raises:
            ValueError: When a value is missing, unknown, or not allowed.

        """
        known = {parameter.name for parameter in self.parameters}
        unknown = sorted(set(supplied) - known)
        if unknown:
            raise ValueError(
                f"unknown input(s) for {self.name}: {', '.join(unknown)}. "
                f"fix: run 'brave exec {self.name} --help' to see accepted inputs"
            )
        resolved: dict[str, str] = {}
        missing: list[str] = []
        for parameter in self.parameters:
            if parameter.name in supplied:
                value = supplied[parameter.name]
                if parameter.choices is not None and value not in parameter.choices:
                    raise ValueError(
                        f"invalid value for {self.name} {parameter.name}: {value!r}. "
                        f"fix: use one of {', '.join(parameter.choices)}"
                    )
                resolved[parameter.name] = value
            elif parameter.required:
                missing.append(parameter.name)
            elif parameter.default is not None:
                resolved[parameter.name] = parameter.default
        if missing:
            example = " ".join(
                self._input_example(parameter) for parameter in self.parameters if parameter.name in missing
            )
            raise ValueError(
                f"missing required input(s) for {self.name}: {', '.join(missing)}. "
                f"fix: brave exec {self.name} {example}"
            )
        return resolved

    @staticmethod
    def _input_example(parameter: CliParameter) -> str:
        """Return the CLI form of one input: a bare value for positionals, else a flag."""
        if parameter.positional:
            return "<value>"
        return f"--{parameter.name.replace('_', '-')} <value>"

    def invoke(self, supplied: dict[str, str]) -> CliResult:
        """Validate the inputs and run the handler.

        Raises:
            ValueError: When the inputs are invalid. Handler errors propagate unchanged.

        """
        return self.handler(self.resolve_inputs(supplied))
