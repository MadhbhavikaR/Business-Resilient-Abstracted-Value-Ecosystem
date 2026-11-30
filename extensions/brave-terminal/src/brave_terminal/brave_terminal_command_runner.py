"""Async shell command runner with a hard timeout."""

from __future__ import annotations

import asyncio
import os
from collections.abc import Mapping, Sequence

from brave_terminal.brave_terminal_command_result import CommandResult
from brave_terminal.brave_terminal_shell_session import ShellSession, is_powershell, supports_persistent_state

_COLOUR_ENV = {"FORCE_COLOR": "1", "CLICOLOR_FORCE": "1"}


class CommandRunner:
    """Runs one command in a shell and kills it on timeout.

    Args:
        shell: Shell argv prefix, for example ``("bash", "-l")``. ``None`` selects
            the platform default: ``/bin/sh`` on POSIX, ``powershell`` on Windows.
        session: Optional shell session. When set on a POSIX shell, the working
            directory and environment carry over from one command to the next.
        colour: When True, child processes are asked to keep ANSI colour output.
    """

    def __init__(
        self,
        shell: Sequence[str] | None = None,
        session: ShellSession | None = None,
        colour: bool = False,
    ) -> None:
        self._shell = tuple(shell) if shell else None
        self._session = session if supports_persistent_state(self._shell) else None
        self._colour = colour

    async def run(self, command: str, timeout_seconds: float) -> CommandResult:
        if self._session is None:
            return await self._execute(self.shell_argv(command), None, self._child_env(None), timeout_seconds)

        session = self._session
        state_path = session.new_state_path()
        try:
            result = await self._execute(
                self.shell_argv(session.wrap(command, state_path)),
                session.cwd,
                self._child_env(session.env),
                timeout_seconds,
            )
            if not result.timed_out:
                session.capture(state_path)
            return result
        finally:
            session.discard(state_path)

    def shell_argv(self, command: str) -> list[str]:
        if self._shell is None:
            if os.name == "nt":
                return ["powershell", "-NoProfile", "-Command", command]
            return ["/bin/sh", "-c", command]
        flag = "-Command" if is_powershell(self._shell[0]) else "-c"
        return [*self._shell, flag, command]

    def _child_env(self, session_env: Mapping[str, str] | None) -> dict[str, str] | None:
        if session_env is None and not self._colour:
            return None
        env = dict(os.environ if session_env is None else session_env)
        if self._colour:
            env.update(_COLOUR_ENV)
        return env

    async def _execute(
        self,
        argv: list[str],
        cwd: str | None,
        env: dict[str, str] | None,
        timeout_seconds: float,
    ) -> CommandResult:
        process = await asyncio.create_subprocess_exec(
            *argv,
            cwd=cwd,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            raw, _ = await asyncio.wait_for(process.communicate(), timeout=timeout_seconds)
        except asyncio.TimeoutError:
            process.kill()
            raw, _ = await process.communicate()
            return CommandResult(None, raw.decode(errors="replace").rstrip(), True)
        return CommandResult(process.returncode, raw.decode(errors="replace").rstrip(), False)
