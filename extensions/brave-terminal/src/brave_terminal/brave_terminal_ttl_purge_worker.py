"""Managed worker that periodically purges expired ``!`` bus entries."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from brave_terminal.brave_terminal_output_file_store import OutputFileStore
from brave_terminal.brave_terminal_output_channel import TerminalOutputChannel

PURGE_INTERVAL_SECONDS = 1.0


class TtlPurgeWorker:
    """Purges expired bus entries and expired output files on a fixed interval until cancelled."""

    def __init__(
        self,
        channel: TerminalOutputChannel,
        files: OutputFileStore,
        interval_seconds: float = PURGE_INTERVAL_SECONDS,
    ) -> None:
        self._channel = channel
        self._files = files
        self._interval = interval_seconds

    async def run(self, emit: Callable[[str, dict[str, object]], Awaitable[None]]) -> None:
        while True:
            await asyncio.sleep(self._interval)
            self._channel.purge_expired()
            self._files.purge_expired()
