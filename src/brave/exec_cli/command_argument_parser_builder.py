"""Build argparse parsers from declared command parameters."""

from __future__ import annotations

import argparse

from brave_core_sdk import CliCommand, CliParameter

_RESERVED_NAMES: frozenset[str] = frozenset({"json", "help"})


class CommandArgumentParserBuilder:
    """Turn a ``CliCommand`` into an ``argparse`` parser and back into inputs.

    Required positional parameters must come before optional ones, because
    argparse cannot place a required value after an optional one.
    """

    def build(self, command: CliCommand) -> argparse.ArgumentParser:
        """Return a parser whose ``--help`` lists the command's parameters."""
        parser = argparse.ArgumentParser(
            prog=f"brave exec {command.name}",
            description=command.summary,
        )
        parser.add_argument(
            "--json",
            action="store_true",
            help="print a JSON envelope instead of text",
        )
        seen_optional_positional = False
        for parameter in command.parameters:
            self._check_name(command, parameter)
            if parameter.positional:
                if parameter.required and seen_optional_positional:
                    raise ValueError(
                        f"command {command.name!r}: required positional "
                        f"{parameter.name!r} follows an optional one"
                    )
                seen_optional_positional = seen_optional_positional or not parameter.required
                self._add_positional(parser, parameter)
            else:
                self._add_option(parser, parameter)
        return parser

    def to_inputs(self, namespace: argparse.Namespace, command: CliCommand) -> dict[str, str]:
        """Return the parsed values that were given, keyed by parameter name."""
        inputs: dict[str, str] = {}
        for parameter in command.parameters:
            value = getattr(namespace, parameter.name)
            if value is not None:
                inputs[parameter.name] = str(value)
        return inputs

    @staticmethod
    def _check_name(command: CliCommand, parameter: CliParameter) -> None:
        if parameter.name in _RESERVED_NAMES:
            raise ValueError(f"command {command.name!r}: parameter name {parameter.name!r} is reserved")

    @staticmethod
    def _help_text(parameter: CliParameter) -> str:
        text = parameter.description
        if parameter.choices:
            text += f" (choices: {', '.join(parameter.choices)})"
        if parameter.default is not None:
            text += f" (default: {parameter.default})"
        return text

    def _add_positional(self, parser: argparse.ArgumentParser, parameter: CliParameter) -> None:
        if parameter.required:
            parser.add_argument(
                parameter.name,
                help=self._help_text(parameter),
                choices=parameter.choices,
            )
        else:
            parser.add_argument(
                parameter.name,
                nargs="?",
                default=None,
                help=self._help_text(parameter),
                choices=parameter.choices,
            )

    def _add_option(self, parser: argparse.ArgumentParser, parameter: CliParameter) -> None:
        flag = "--" + parameter.name.replace("_", "-")
        text = self._help_text(parameter)
        if parameter.required:
            text = f"required. {text}"
        parser.add_argument(
            flag,
            dest=parameter.name,
            default=None,
            help=text,
            choices=parameter.choices,
        )
