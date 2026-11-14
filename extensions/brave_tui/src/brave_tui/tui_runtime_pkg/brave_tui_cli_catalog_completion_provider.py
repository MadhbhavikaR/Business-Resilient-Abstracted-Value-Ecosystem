"""Completion provider that reads flags and choices from the live CLI command list."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import logging

from brave_core_sdk.cli_command import CliCommand
from brave_core_sdk.cli_completion_provider import CliCompletionProvider
from brave_core_sdk.completion_item import CompletionItem

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class CliCatalogCompletionProvider:
    """Suggest CLI flags and choices for every command the engine currently exposes.

    Attributes:
        commands: Returns the current ``CliCommand`` declarations. It is called on
            each suggestion request, so hot-reloaded extensions are picked up.
    """

    commands: Callable[[], tuple[CliCommand, ...]]

    def complete(self, command_token: str, suffix_text: str) -> tuple[CompletionItem, ...]:
        try:
            current = self.commands()
        except ValueError as exc:
            _log.warning("cli completion skipped: %s", exc)
            return ()
        return CliCompletionProvider(commands=current).complete(command_token, suffix_text)
