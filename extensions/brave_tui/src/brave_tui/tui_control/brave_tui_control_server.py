"""Serve control requests from BRAVE commands inside the running TUI."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING

from textual.pilot import Pilot

if TYPE_CHECKING:
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp

_logger = logging.getLogger(__name__)
_MAX_REQUEST_BYTES = 64 * 1024


class TuiControlServer:
    """Accept one JSON request per connection on a Unix socket and act on the TUI.

    Requests:
        ``{"action": "screen"}`` returns the screen name and its text.
        ``{"action": "keys", "keys": [...]}`` presses Textual key names.
        ``{"action": "command", "command": "...", "args": [...]}`` runs a command.

    """

    def __init__(self, app: TuiApp, path: Path) -> None:
        """Store the app to control and the socket path to bind."""
        self._app = app
        self._path = path

    async def serve(self) -> None:
        """Serve requests until the TUI stops, then remove the socket file.

        Another running TUI keeps the socket. This TUI then logs an error and
        serves nothing.
        """
        if await self._socket_in_use():
            _logger.error("TUI remote control is off: %s belongs to another BRAVE TUI", self._path)
            return
        self._path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._path.unlink(missing_ok=True)
        server = await asyncio.start_unix_server(self._handle, path=str(self._path), limit=_MAX_REQUEST_BYTES)
        os.chmod(self._path, 0o600)
        try:
            async with server:
                await server.serve_forever()
        finally:
            self._path.unlink(missing_ok=True)

    async def _socket_in_use(self) -> bool:
        if not self._path.exists():
            return False
        try:
            _reader, writer = await asyncio.open_unix_connection(str(self._path))
        except (ConnectionRefusedError, FileNotFoundError):
            return False
        writer.close()
        await writer.wait_closed()
        return True

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            response = await self._respond(await reader.readline())
            writer.write(json.dumps(response).encode() + b"\n")
            await writer.drain()
        finally:
            writer.close()

    async def _respond(self, line: bytes) -> dict[str, object]:
        try:
            request = json.loads(line)
            action = request["action"]
        except (ValueError, KeyError, TypeError) as error:
            return _failure(f"invalid request ({error}). fix: send one JSON object with an 'action' key")
        try:
            if action == "screen":
                return {"ok": True, **self._screen()}
            if action == "keys":
                await Pilot(self._app).press(*_string_list(request, "keys"))
                return {"ok": True}
            if action == "command":
                command = _string(request, "command")
                args = _string_list(request, "args", required=False)
                registry = self._app.command_registry
                if not registry.exists(command):
                    return _failure(f"unknown command {command!r}. fix: use a registered command name")
                if self._app.locked_mode and not registry.is_allowed_in_locked_mode(command):
                    return _failure(
                        f"command {command!r} is blocked while a workflow runs. fix: wait for it to finish"
                    )
                self._app.run_command_with_args(command, args)
                return {"ok": True}
        except ValueError as error:
            return _failure(str(error))
        except Exception:
            _logger.exception("TUI control action %r failed", action)
            return _failure(f"action {action!r} failed; see the TUI log")
        return _failure(f"unknown action {action!r}. fix: use screen, keys, or command")

    def _screen(self) -> dict[str, object]:
        screen = self._app.screen
        # Textual has no public text export. The compositor holds the rendered lines.
        strips = screen._compositor.render_strips()
        return {
            "screen": type(screen).__name__,
            "text": "\n".join(strip.text.rstrip() for strip in strips),
        }


def _string(request: dict[str, object], name: str) -> str:
    value = request.get(name)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name!r} must be a non-empty string. fix: pass '{name}' as text")
    return value


def _string_list(request: dict[str, object], name: str, required: bool = True) -> list[str]:
    value = request.get(name, [])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{name!r} must be a list of strings. fix: pass '{name}' as a JSON array of strings")
    if required and not value:
        raise ValueError(f"{name!r} is empty. fix: pass at least one value in '{name}'")
    return value


def _failure(message: str) -> dict[str, object]:
    return {"ok": False, "error": message}
