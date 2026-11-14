"""Screen-local model for command_center state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandCenterScreenModel:
    """Command center model values passed across screen/controller/service."""

    suggestion_rows: int = 5
