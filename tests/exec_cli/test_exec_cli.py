"""Package-level rules for brave.exec_cli: one invocation path and no TUI imports."""

from __future__ import annotations

import ast
from pathlib import Path

from brave.core.config.models import Config
from brave.exec_cli.command_argument_parser_builder import CommandArgumentParserBuilder
from brave.exec_cli.command_catalog import CommandCatalog
from brave.exec_cli.slash_command_adapter import SlashCommandAdapter
from brave_core_sdk import CliCommand, CliParameter, CliResult
from doubles.exec_cli.commands_extension import CommandsExtension

_PACKAGE = Path(__file__).resolve().parents[2] / "src" / "brave" / "exec_cli"
_FORBIDDEN = ("brave_tui", "tui_runtime", "textual")


def test_argparse_and_slash_produce_identical_inputs_for_the_same_command() -> None:
    seen: list[dict[str, str]] = []
    command = CliCommand(
        name="contracts:get",
        summary="fetch",
        handler=lambda inputs: (seen.append(dict(inputs)), CliResult(text=""))[1],
        parameters=(
            CliParameter(name="contract_id", description="id", required=True, positional=True),
            CliParameter(name="version", description="v", default="1.0.0"),
        ),
    )

    builder = CommandArgumentParserBuilder()
    parsed = builder.build(command).parse_args(["c-1", "--version", "2.0.0"])
    command.invoke(builder.to_inputs(parsed, command))

    adapter = SlashCommandAdapter(
        CommandCatalog.build({"demo": CommandsExtension((command,))}, Config(values={}))
    )  # type: ignore[dict-item]
    adapter.execute("/contracts:get contract_id=c-1 version=2.0.0")

    assert seen[0] == seen[1]


def test_exec_cli_package_never_imports_the_tui() -> None:
    offenders: list[str] = []
    for path in _PACKAGE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            offenders.extend(f"{path.name}: {n}" for n in names if any(f in n for f in _FORBIDDEN))
    assert offenders == []
