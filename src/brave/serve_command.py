"""Serve a BRAVE TUI session in a web browser."""

from __future__ import annotations

import argparse
import shlex
import sys

from brave.brave_serve_server import BraveServeServer


class ServeCommand:
    """Run a BRAVE CLI invocation in a web browser."""

    def main(self, argv: list[str]) -> int:
        """Parse serve options and run the browser server.

        Args:
            argv: Arguments after ``brave serve``. Use ``--`` before BRAVE arguments.

        Returns:
            Process exit code. ``0`` after Ctrl+C.

        """
        serve_args, brave_args = self._split_args(argv)
        parser = self._build_parser()
        options = parser.parse_args(serve_args)
        command = self._brave_command(brave_args)
        server = BraveServeServer(command, options.host, options.port, title=options.title)
        try:
            server.serve(debug=options.dev)
        except OSError as exc:
            print(
                f"error: cannot serve on {options.host}:{options.port}: {exc.strerror or exc}. "
                "fix: pass --port <free port>",
                file=sys.stderr,
            )
            return 1
        return 0

    @staticmethod
    def _split_args(argv: list[str]) -> tuple[list[str], list[str]]:
        if "--" not in argv:
            return list(argv), []
        index = argv.index("--")
        return argv[:index], argv[index + 1 :]

    @staticmethod
    def _build_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="brave serve",
            description="Serve the BRAVE TUI in a web browser. Pass BRAVE arguments after --.",
            epilog="Example: brave serve --port 8000 -- extensions/brave_tui",
        )
        parser.add_argument("--host", default="localhost", help="Host to bind (default: localhost).")
        parser.add_argument("--port", type=int, default=8000, help="Port to bind (default: 8000).")
        parser.add_argument("--title", default="BRAVE", help="Browser tab title (default: BRAVE).")
        parser.add_argument("--dev", action="store_true", help="Enable Textual devtools.")
        return parser

    @staticmethod
    def _brave_command(brave_args: list[str]) -> str:
        return shlex.join([sys.executable, "-m", "brave.run", *brave_args])
