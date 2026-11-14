"""Resolves a harness executable name to a path on PATH."""

from __future__ import annotations

import shutil

from brave_agents_sdk.harness_unavailable_error import HarnessUnavailableError


class CommandResolver:
    """Finds executables and fails with a clear message when one is missing."""

    def resolve(self, executable: str) -> str:
        """Return the full path of an executable.

        Args:
            executable: Command name or absolute path.

        Raises:
            HarnessUnavailableError: If the executable is not found.
        """
        found = shutil.which(executable)
        if found is None:
            raise HarnessUnavailableError(f"harness executable not found: {executable}")
        return found
