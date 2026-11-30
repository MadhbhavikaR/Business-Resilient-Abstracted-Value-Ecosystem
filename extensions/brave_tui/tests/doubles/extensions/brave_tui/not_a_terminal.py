"""Stdout stand-in that reports no terminal."""


class NotATerminal:
    """Stand-in for stdout when no terminal is attached."""

    def isatty(self) -> bool:
        """Report that the stream is not a terminal.

        Returns:
            Always False.
        """
        return False
