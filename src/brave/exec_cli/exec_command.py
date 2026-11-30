"""Entry point for ``brave exec``: start extensions headless, then run one command."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import TYPE_CHECKING

from brave.core.exceptions.base import BraveError
from brave.engine import configure_logging
from brave.exec_cli.command_argument_parser_builder import CommandArgumentParserBuilder
from brave.exec_cli.command_catalog import CommandCatalog
from brave.exec_cli.exec_output_renderer import ExecOutputRenderer
from brave_core_sdk import CliResult

if TYPE_CHECKING:
    from brave.app_runner import AppRunner

_logger: logging.Logger = logging.getLogger(__name__)
_EXIT_OK = 0
_EXIT_COMMAND_FAILED = 1
_EXIT_USAGE = 2


class ExecCommand:
    """Run ``brave exec [options] COMMAND [inputs]`` without the TUI.

    Exit codes: 0 success, 1 command failed, 2 usage or invalid input.
    """

    def __init__(self, runner: AppRunner) -> None:
        self._runner = runner
        self._builder = CommandArgumentParserBuilder()

    def main(self, argv: list[str]) -> int:
        """Parse ``argv`` and return a process exit code."""
        try:
            return self._main(argv)
        except SystemExit as exit_request:
            # argparse exits for --help and usage errors; convert to a return code.
            code = exit_request.code
            return code if isinstance(code, int) else _EXIT_USAGE

    def _main(self, argv: list[str]) -> int:
        head = self._build_head_parser()
        options = head.parse_args(argv)
        if not options.list and not options.command_argv:
            head.print_help()
            return _EXIT_USAGE

        configure_logging({"log.level": str(options.log_level)})
        if not options.extensions:
            print("no extension sources given — no commands are available", file=sys.stderr)
        try:
            engine = self._runner.start_platform(
                list(options.extensions),
                list(options.configs),
                master_key_mode=str(options.master_key_mode),
                log_level=str(options.log_level),
            )
        except (ValueError, BraveError) as error:
            print(f"error: {error}", file=sys.stderr)
            return _EXIT_USAGE
        except OSError as error:
            print(f"error: {error}", file=sys.stderr)
            print(
                "fix: check that every --extension path exists and contains extension.yaml",
                file=sys.stderr,
            )
            return _EXIT_USAGE
        try:
            catalog = CommandCatalog.build(engine.extensions, engine.config)
            if options.list:
                entries = catalog.entries()
                print(ExecOutputRenderer.render_list(entries, as_json=options.json))
                return _EXIT_OK
            return self._run_command(catalog, options.command_argv, options.json)
        finally:
            engine.stop()

    def _run_command(self, catalog: CommandCatalog, command_argv: list[str], as_json: bool) -> int:
        name, rest = command_argv[0], command_argv[1:]
        try:
            entry = catalog.get(name)
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            return _EXIT_USAGE

        command_parser = self._builder.build(entry.command)
        parsed = command_parser.parse_args(rest)
        as_json = as_json or bool(parsed.json)
        try:
            result: CliResult = entry.command.invoke(self._builder.to_inputs(parsed, entry.command))
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            return _EXIT_USAGE
        except Exception:
            _logger.exception("command %s failed", name)
            print(f"error: command {name} failed; see logs for details", file=sys.stderr)
            return _EXIT_COMMAND_FAILED

        rendered = ExecOutputRenderer.render_result(name, result, as_json=as_json)
        if rendered:
            print(rendered)
        return result.exit_code

    @staticmethod
    def _build_head_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="brave exec",
            description=(
                "Run an extension command without the TUI. "
                "Global options must come before COMMAND. "
                "Run 'brave exec --list' to see commands, "
                "and 'brave exec COMMAND --help' for its inputs."
            ),
        )
        parser.add_argument(
            "--extension",
            dest="extensions",
            action="append",
            default=[],
            metavar="SOURCE",
            help="extension source: local path, local:<path>, pypi:<pkg>==<ver>, "
            "git:<repo>, zip:<archive>. Repeatable.",
        )
        parser.add_argument(
            "--config",
            dest="configs",
            action="append",
            default=[],
            metavar="FILE",
            help="central config file, repeatable in precedence order",
        )
        parser.add_argument(
            "--master-key-mode",
            choices=("auto", "prompt", "env", "managed"),
            default="auto",
            help="secrets master-key mode (default: auto)",
        )
        parser.add_argument(
            "--log-level",
            choices=("debug", "info", "warning", "error", "critical"),
            default="warning",
            help="log level written to stderr (default: warning)",
        )
        parser.add_argument("--list", action="store_true", help="list every available command")
        parser.add_argument("--json", action="store_true", help="print JSON instead of text")
        parser.add_argument(
            "command_argv",
            nargs=argparse.REMAINDER,
            metavar="COMMAND [INPUTS]",
            help="command name followed by its inputs",
        )
        return parser
