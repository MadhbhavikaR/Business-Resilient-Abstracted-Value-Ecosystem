"""Starts the TTL purge worker once, from inside the running TUI event loop."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

InputHandler = Callable[..., None]
PurgeWorker = Callable[[Callable[..., Awaitable[None]]], Awaitable[None]]


class TtlPurgeScheduler:
    """Spawns the purge worker on first use. ``run`` cannot spawn tasks: no loop yet."""

    def __init__(self, sdk: object, source_extension: str, worker: PurgeWorker) -> None:
        self._sdk = sdk
        self._source = source_extension
        self._worker = worker
        self._started = False

    def start_once(self) -> None:
        if self._started:
            return
        self._sdk.runtime.spawn("terminal-ttl-purge", self._source, self._worker, persistent=True)
        self._started = True

    def guard(self, handler: InputHandler) -> InputHandler:
        """Return a prefix handler that starts the purge worker before ``handler`` runs."""

        def _guarded(app: object, raw: str, *extra: object) -> None:
            self.start_once()
            handler(app, raw, *extra)

        return _guarded
