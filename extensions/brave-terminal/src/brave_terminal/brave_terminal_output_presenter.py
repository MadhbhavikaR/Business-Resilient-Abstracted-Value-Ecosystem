"""Turns a finished command into a colored bottom panel block, with a file when truncated."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from brave_terminal.brave_terminal_command_result import CommandResult
from brave_terminal.brave_terminal_output_file_store import OutputFileStore
from brave_terminal.brave_terminal_settings import TerminalSettings

if TYPE_CHECKING:
    from brave_tui_sdk.extension_sdk import TuiExtensionSdk

_LOGGER = logging.getLogger("brave.terminal")
_OK_STYLE = "bold green"
_FAIL_STYLE = "bold red"
_NOTICE_SAVED = "Output truncated. Full output: {path}"
_NOTICE_NOT_SAVED = "Output truncated. Full output could not be saved."
INLINE_ACCENT = "magenta"
BLOCKING_ACCENT = "cyan"


class OutputPresenter:
    """Appends ``> command``, the output, and a status footer to the bottom panel."""

    def __init__(
        self,
        sdk: TuiExtensionSdk,
        files: OutputFileStore,
        settings: TerminalSettings,
    ) -> None:
        self._sdk = sdk
        self._files = files
        self._settings = settings

    def present(
        self,
        command: str,
        result: CommandResult,
        timeout_seconds: float,
        *,
        accent: str,
    ) -> None:
        preview = self._settings.output_preview_lines
        notice = ""
        if len(result.output.splitlines()) > preview:
            notice = self._save_notice(command, result.output)
        footer, style = _status(result, timeout_seconds)
        self._sdk.runtime.append_bottom_panel(
            header=f"> {command}",
            body=result.output,
            footer=footer,
            footer_style=style,
            preview_lines=preview,
            notice=notice,
            accent=accent,
        )

    def present_start_failure(self, command: str, error: str) -> None:
        self._sdk.runtime.append_bottom_panel(
            header=f"> {command}",
            body=error,
            footer="[could not start]",
            footer_style=_FAIL_STYLE,
            accent=BLOCKING_ACCENT,
        )

    def present_refusal(self, command: str, reason: str) -> None:
        self._sdk.runtime.append_bottom_panel(
            header=f"> {command}",
            body=reason,
            footer="[not run]",
            footer_style=_FAIL_STYLE,
            accent=BLOCKING_ACCENT,
        )

    def _save_notice(self, command: str, output: str) -> str:
        try:
            path = self._files.save(command, output)
        except OSError:
            _LOGGER.error("could not save full terminal output for %r", command, exc_info=True)
            return _NOTICE_NOT_SAVED
        return _NOTICE_SAVED.format(path=path)


def _status(result: CommandResult, timeout_seconds: float) -> tuple[str, str]:
    if result.timed_out:
        return f"[timed out after {timeout_seconds:g}s; process killed]", _FAIL_STYLE
    if result.exit_code == 0:
        return "[exit code 0]", _OK_STYLE
    return f"[exit code {result.exit_code}]", _FAIL_STYLE
