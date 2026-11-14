"""Model contract for command-palette component."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandPaletteComponentModel:
    """Typed command-palette contract values passed across controller/service."""

    region: str = "command-palette-region"
