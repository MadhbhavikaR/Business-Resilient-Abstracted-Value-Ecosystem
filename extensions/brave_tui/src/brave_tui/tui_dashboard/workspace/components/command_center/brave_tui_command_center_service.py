"""Business service for command_center behavior."""


class CommandCenterService:
    """Command-center business logic helpers."""

    @staticmethod
    def normalize_rows(rows: int) -> int:
        return max(1, int(rows))
