"""Argument parsing and dispatch for the ``brave-core-sdk extension`` command group."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave_core_sdk.extension_cli.extension_packager import ExtensionPackager
from brave_core_sdk.extension_cli.extension_scaffolder import ExtensionScaffolder
from brave_core_sdk.extension_cli.extension_test_runner import ExtensionTestRunner
from brave_core_sdk.extension_cli.extension_validator import ExtensionValidator


class ExtensionCommandRouter:
    """Route ``brave-core-sdk extension <command>`` to the matching tool.

    ``run`` needs the platform runtime, which is not part of the SDK. The host passes
    its runner as ``run_handler``; without one, the ``run`` subcommand is not offered.
    """

    def __init__(self, run_handler: Callable[..., int] | None = None) -> None:
        """Store the optional handler that runs the ``run`` subcommand."""
        self._run_handler = run_handler

    def main(self, argv: list[str] | None = None) -> int:
        """Run one subcommand and return a process exit code."""
        parser = self._build_parser()
        args = parser.parse_args(argv)
        try:
            return int(args.handler(args))
        except ExtensionCliError as exc:
            print(f"error: {exc}", file=sys.stderr)
            print(f"  fix: {exc.fix}", file=sys.stderr)
            return 1

    def _build_parser(self) -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="brave-core-sdk extension",
            description="Create, check, test, run, and package BRAVE extensions.",
        )
        commands = parser.add_subparsers(dest="command", required=True)

        init = commands.add_parser("init", help="create a new extension directory")
        init.add_argument("directory", help="new directory to create, for example my-extension")
        init.set_defaults(handler=self._init)

        entries = [
            ("validate", self._validate, "check manifest, SDK range, entry point, and layout"),
            ("test", self._test, "run the extension tests"),
        ]
        if self._run_handler is not None:
            entries.append(("run", self._run, "run the extension locally"))
        entries.append(("package", self._package, "build dist/<name>-<version>.zip"))

        for command, handler, help_text in entries:
            sub = commands.add_parser(command, help=help_text)
            sub.add_argument(
                "directory",
                nargs="?",
                default=".",
                help="extension directory (default: current directory)",
            )
            sub.set_defaults(handler=handler)
            if command == "run":
                sub.add_argument(
                    "--log-level",
                    choices=("debug", "info", "warning", "error", "critical"),
                    default="warning",
                    help="log level written to stderr (default: warning)",
                )
        return parser

    @staticmethod
    def _init(args: argparse.Namespace) -> int:
        target = Path(args.directory)
        written = ExtensionScaffolder().scaffold(target)
        print(f"created {len(written)} files in {target.resolve()}")
        print(f"next: cd {target} && brave-core-sdk extension validate")
        return 0

    @staticmethod
    def _validate(args: argparse.Namespace) -> int:
        root = Path(args.directory).resolve()
        result = ExtensionValidator().validate(root)
        for diagnostic in result.diagnostics:
            print(diagnostic.format())
        if result.is_valid:
            print(f"valid: {root} ({len(result.warnings)} warning(s))")
            return 0
        print(f"invalid: {len(result.errors)} error(s) in {root}")
        return 1

    @staticmethod
    def _test(args: argparse.Namespace) -> int:
        return ExtensionTestRunner().run(Path(args.directory).resolve())

    def _run(self, args: argparse.Namespace) -> int:
        root = Path(args.directory).resolve()
        result = ExtensionValidator().validate(root)
        if not result.is_valid:
            for diagnostic in result.errors:
                print(diagnostic.format())
            print("run stopped: fix the errors above first", file=sys.stderr)
            return 1
        assert self._run_handler is not None
        return self._run_handler(root, log_level=args.log_level)

    @staticmethod
    def _package(args: argparse.Namespace) -> int:
        archive = ExtensionPackager().package(Path(args.directory).resolve())
        print(f"packaged: {archive}")
        return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point for the ``brave-core-sdk`` console script."""
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] != "extension":
        print("usage: brave-core-sdk extension {init,validate,test,package} ...", file=sys.stderr)
        return 2
    return ExtensionCommandRouter().main(args[1:])
