"""MCP server entries that a caller passes to a harness, and their parser."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

_ALLOWED_KEYS = frozenset({"name", "command", "args", "env", "secret_refs"})


@dataclass(frozen=True)
class HarnessMcpServer:
    """One MCP server that the harness starts for a run. Secret values stay in memory only.

    Attributes:
        name: Server name shown to the model.
        command: Executable that starts the server.
        args: Arguments for the executable.
        env: Environment variables for the server process, with secret references resolved.
    """

    name: str
    command: str
    args: tuple[str, ...] = ()
    env: dict[str, str] = field(default_factory=dict)


def parse_mcp_servers(
    raw: Sequence[Mapping[str, Any]] | None,
    resolve_secret: Callable[[str], str],
) -> tuple[HarnessMcpServer, ...]:
    """Convert plain ``mcp_servers`` entries into ``HarnessMcpServer`` objects.

    Each entry has ``name``, ``command``, and optional ``args``, ``env``, and
    ``secret_refs``. A secret reference maps an env name to a reference such as
    ``auth:sar``. ``resolve_secret`` returns the value for each reference.

    Raises:
        ValueError: When an entry has an unknown key, a missing name or command,
            a duplicate name, or the same env name in ``env`` and ``secret_refs``.
    """
    if not raw:
        return ()
    if isinstance(raw, (str, bytes)) or not isinstance(raw, Sequence):
        raise ValueError("mcp_servers must be a list. fix: pass a list of server objects.")
    servers: list[HarnessMcpServer] = []
    names: set[str] = set()
    for index, entry in enumerate(raw):
        if not isinstance(entry, Mapping):
            raise ValueError(f"mcp_servers[{index}] must be an object. fix: pass name, command, args, env.")
        unknown = sorted(set(entry) - _ALLOWED_KEYS)
        if unknown:
            raise ValueError(
                f"mcp_servers[{index}] has unknown keys {unknown}. "
                "fix: use name, command, args, env, and secret_refs."
            )
        name = _required_text(entry, "name", index)
        if name in names:
            raise ValueError(
                f"mcp_servers[{index}] name '{name}' is used twice. fix: give each server a unique name."
            )
        names.add(name)
        command = _required_text(entry, "command", index)
        args = _text_list(entry.get("args"), f"mcp_servers[{index}].args")
        env = _text_map(entry.get("env"), f"mcp_servers[{index}].env")
        references = _text_map(entry.get("secret_refs"), f"mcp_servers[{index}].secret_refs")
        shared = sorted(set(env) & set(references))
        if shared:
            raise ValueError(
                f"mcp_servers[{index}] sets {shared} in both env and secret_refs. "
                "fix: set each name in one place only."
            )
        for env_name, reference in references.items():
            env[env_name] = resolve_secret(reference)
        servers.append(HarnessMcpServer(name=name, command=command, args=tuple(args), env=env))
    return tuple(servers)


def _required_text(entry: Mapping[str, Any], key: str, index: int) -> str:
    value = entry.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"mcp_servers[{index}].{key} must be a non-empty string. fix: set {key}.")
    return value


def _text_list(value: Any, label: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise ValueError(f"{label} must be a list of strings. fix: pass a list.")
    if not all(isinstance(item, str) for item in value):
        raise ValueError(f"{label} must contain only strings. fix: pass strings.")
    return list(value)


def _text_map(value: Any, label: str) -> dict[str, str]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be an object of strings. fix: pass a mapping.")
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        raise ValueError(f"{label} must map strings to strings. fix: pass strings only.")
    return dict(value)
