"""Run an extension's pytest suite with its ``src`` directory on the path."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError

NO_TESTS_COLLECTED: int = 5


class ExtensionTestRunner:
    """Run ``pytest`` for one extension directory and return its exit code."""

    def run(self, root: Path) -> int:
        """Run tests in ``root/tests`` and stream pytest output to the console."""
        if importlib.util.find_spec("pytest") is None:
            raise ExtensionCliError(
                message="pytest is not installed in this Python environment",
                fix=(
                    "Install pytest (for example 'uv pip install pytest'), "
                    "then run 'brave-core-sdk extension test' again."
                ),
            )
        tests_dir = root / "tests"
        if not tests_dir.is_dir():
            raise ExtensionCliError(
                message=f"no tests directory at {tests_dir}",
                fix="Create tests/ with at least one test_*.py file.",
            )
        env = dict(os.environ)
        src_dir = str(root / "src")
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [src_dir, env.get("PYTHONPATH", "")]))
        completed = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", str(tests_dir)],
            cwd=root,
            env=env,
            check=False,
        )
        if completed.returncode == NO_TESTS_COLLECTED:
            print(
                "error: tests/: pytest collected no test functions\n"
                "  fix: Add tests/test_<name>.py with a function named test_..., "
                "for example: def test_smoke(): assert True",
                file=sys.stderr,
            )
        return int(completed.returncode)
