"""Command-line entry point that runs the platform with discovered extensions."""

from __future__ import annotations

import sys

from brave.app_runner import AppRunner

_DEFAULT_RUNNER = AppRunner()


def main(argv: list[str] | None = None) -> int:
    """Console entrypoint for ``brave.run:main``."""
    return _DEFAULT_RUNNER.main(argv)


if __name__ == "__main__":
    sys.exit(main())
