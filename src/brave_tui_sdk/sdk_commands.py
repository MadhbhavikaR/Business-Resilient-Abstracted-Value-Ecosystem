"""SDK namespace for registering and completing slash commands."""

from __future__ import annotations

from collections.abc import Callable

CommandHandler = Callable[[object, list[str]], str | None]


class TuiSdkCommands:
    """Command helper methods available to extensions."""

    def __init__(self, registry: object) -> None:
        """Store command registry adapter.

        Args:
            registry: Runtime command registry.

        """
        self._registry = registry

    def register(
        self,
        command: str,
        description: str = "",
        handler: CommandHandler | None = None,
        allow_when_locked: bool = False,
        man_page: str = "",
    ) -> None:
        """Register one slash command.

        Args:
            command: Slash command name, for example ``"/login"``.
            description: Human-friendly summary shown in autocomplete.
            handler: Callable executed when the command runs.
            allow_when_locked: Whether the command can run in locked mode.
            man_page: Markdown manual content opened by ``/command:?``.

        """
        self._registry.register(
            command=command,
            description=description,
            handler=handler,
            allow_when_locked=allow_when_locked,
            man_page=man_page,
        )

    def complete(self, query: str, locked_mode: bool = False, limit: int = 8) -> list[str]:
        """Return command name suggestions for a partially typed query.

        Args:
            query: Raw input text currently typed by the user.
            locked_mode: True when command execution is lock-restricted.
            limit: Maximum number of command names to return.

        Returns:
            list[str]: Suggested command names.

        """
        return self._registry.complete(query, locked_mode=locked_mode, limit=limit)
