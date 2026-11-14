"""Business service for command-palette component."""


class CommandPaletteComponentService:
    """Encapsulates command-palette specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the command-palette component.

        Returns:
            The string ``"command-palette"``.

        """
        return "command-palette"
