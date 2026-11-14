"""Working directory and exported environment captured after one shell command."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ShellState:
    """Snapshot of the shell after a command: current directory and environment."""

    cwd: str
    env: Mapping[str, str] = field(default_factory=dict)

    @classmethod
    def parse(cls, raw: bytes) -> ShellState | None:
        """Parse NUL-separated output: the working directory, then ``env -0`` entries."""
        entries = raw.split(b"\0")
        cwd = entries[0].decode(errors="replace") if entries else ""
        if not cwd:
            return None
        env: dict[str, str] = {}
        for entry in entries[1:]:
            key, sep, value = entry.partition(b"=")
            if not sep or not key:
                continue
            env[key.decode(errors="replace")] = value.decode(errors="replace")
        return cls(cwd=cwd, env=env)
