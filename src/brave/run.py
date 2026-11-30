"""Command-line entry point that runs the platform with discovered extensions."""

from __future__ import annotations

import sys

from brave.app_runner import AppRunner
from brave.startup_banner import load_banner

_DEFAULT_RUNNER = AppRunner()


def main(argv: list[str] | None = None) -> int:
    """Console entrypoint for ``brave.run:main``."""
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] != "serve":
        print("\n".join(load_banner()), file=sys.stderr)
    return _DEFAULT_RUNNER.main(argv)


if __name__ == "__main__":
    sys.exit(main())
