"""Keeps the working directory and environment between ``!`` commands on a POSIX shell."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePath
from shlex import quote

from brave_terminal.brave_terminal_shell_state import ShellState

_POWERSHELL_NAMES = frozenset({"powershell", "powershell.exe", "pwsh", "pwsh.exe"})


def is_powershell(executable: str) -> bool:
    return PurePath(executable).name.lower() in _POWERSHELL_NAMES


def supports_persistent_state(shell: Sequence[str] | None) -> bool:
    """Return True when the shell understands the POSIX ``sh`` syntax the wrapper uses."""
    if shell:
        return not is_powershell(shell[0])
    return os.name != "nt"


class ShellSession:
    """Holds the cwd and environment that the next ``!`` command starts with.

    The session never runs a command itself. ``CommandRunner`` wraps each command with
    :meth:`wrap`, runs it, and then calls :meth:`capture` with the state file.
    """

    def __init__(self, start_dir: str | None = None) -> None:
        self._cwd = start_dir or os.getcwd()
        self._env: dict[str, str] | None = None

    @property
    def cwd(self) -> str:
        return self._cwd

    @property
    def env(self) -> Mapping[str, str] | None:
        """Environment for the next command, or None to inherit the parent process environment."""
        return self._env

    def new_state_path(self) -> Path:
        handle, name = tempfile.mkstemp(prefix="brave-shell-state-")
        os.close(handle)
        return Path(name)

    def wrap(self, command: str, state_path: Path) -> str:
        """Return the script that runs ``command`` and then saves the shell state.

        The state goes to ``state_path``, so the command output stays unchanged.
        """
        return (
            f"{command}\n"
            "__brave_status=$?\n"
            f"{{ printf '%s\\0' \"$(pwd)\"; env -0; }} > {quote(str(state_path))} 2>/dev/null\n"
            "exit $__brave_status"
        )

    def capture(self, state_path: Path) -> None:
        """Adopt the state written by the last command. An empty file keeps the old state."""
        try:
            raw = state_path.read_bytes()
        except OSError:
            return
        state = ShellState.parse(raw)
        if state is None:
            return
        self._cwd = state.cwd
        self._env = dict(state.env)

    def discard(self, state_path: Path) -> None:
        state_path.unlink(missing_ok=True)

    def restore(self, cwd: str, env: Mapping[str, str] | None) -> bool:
        """Adopt a saved cwd and environment. Returns False and keeps the state when cwd is gone."""
        if not os.path.isdir(cwd):
            return False
        self._cwd = cwd
        self._env = dict(env) if env is not None else None
        return True
