"""Serve a BRAVE TUI session in a web browser.

The command wraps the external ``textual serve`` tool. It does not import Textual.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path


class ServeCommand:
    """Build and run ``textual serve`` for a BRAVE CLI invocation."""

    _TEXTUAL_BIN = "textual"

    def main(self, argv: list[str]) -> int:
        """Parse serve options and run the browser server.

        Args:
            argv: Arguments after ``brave serve``. Use ``--`` before BRAVE arguments.

        Returns:
            Process exit code from the serve tool.

        """
        serve_args, brave_args = self._split_args(argv)
        parser = self._build_parser()
        options = parser.parse_args(serve_args)
        textual_bin = self._textual_binary()
        command = self._brave_command(brave_args)
        argv_out = [str(textual_bin), "serve", "--host", options.host, "--port", str(options.port)]
        if options.title:
            argv_out.extend(["--title", options.title])
        if options.dev:
            argv_out.append("--dev")
        argv_out.extend(["-c", command])
        completed = subprocess.run(argv_out, check=False)
        return completed.returncode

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

    def _textual_binary(self) -> Path:
        candidate = Path(sys.executable).parent / self._TEXTUAL_BIN
        if not candidate.exists():
            raise SystemExit(
                f"brave serve: '{self._TEXTUAL_BIN}' not found next to {sys.executable}. "
                "Install the dev tools with: uv sync --system-certs"
            )
        return candidate

    @staticmethod
    def _brave_command(brave_args: list[str]) -> str:
        return shlex.join([sys.executable, "-m", "brave.run", *brave_args])
