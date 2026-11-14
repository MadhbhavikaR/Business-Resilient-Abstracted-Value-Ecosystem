"""Background thread that removes expired shared file versions."""

from __future__ import annotations

import logging
import threading

from brave.core.shared_files.shared_file_store import SharedFileStore

logger = logging.getLogger(__name__)

DEFAULT_SWEEP_SECONDS = 60.0


class SharedFileCleanupWorker:
    """Call ``purge_expired`` on a fixed interval until stopped."""

    def __init__(
        self,
        store: SharedFileStore,
        ttl_seconds: float,
        *,
        interval_seconds: float = DEFAULT_SWEEP_SECONDS,
    ) -> None:
        self._store = store
        self._ttl_seconds = ttl_seconds
        self._interval_seconds = interval_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Start the sweep thread. Calling it twice has no effect."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="brave-shared-file-cleanup", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the sweep thread and wait for it to exit."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    def sweep_once(self) -> int:
        """Run one purge pass and return the number of removed versions."""
        return self._store.purge_expired(self._ttl_seconds)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                removed = self.sweep_once()
                if removed:
                    logger.info("shared files: removed %d expired version(s)", removed)
            except OSError:
                logger.exception("shared files: cleanup sweep failed")
            self._stop.wait(self._interval_seconds)
