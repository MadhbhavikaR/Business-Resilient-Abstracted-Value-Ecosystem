"""Runtime worker spawn and cancellation manager."""

from __future__ import annotations

import asyncio
import logging
from collections import deque
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from uuid import uuid4

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_events.brave_tui_event_envelope import EventEnvelope
from brave_tui.tui_runtime_pkg.brave_tui_worker_record import WorkerRecord

WorkerFunc = Callable[[Callable[[str, dict[str, object]], Awaitable[None]]], Awaitable[object]]

HISTORY_LIMIT = 50

_log = logging.getLogger(__name__)


class RuntimeWorkerManager:
    """Runs async jobs and emits lifecycle/progress events to the bus."""

    def __init__(self, event_bus: EventBus) -> None:
        self._bus = event_bus
        self._tasks: dict[str, asyncio.Task[object]] = {}
        self._records: dict[str, WorkerRecord] = {}
        self._persistent: set[str] = set()
        self._history: deque[WorkerRecord] = deque(maxlen=HISTORY_LIMIT)

    def spawn(
        self,
        name: str,
        source_extension: str,
        worker: WorkerFunc,
        *,
        persistent: bool = False,
    ) -> str:
        worker_id = str(uuid4())
        record = WorkerRecord(
            worker_id=worker_id,
            name=name,
            source_extension=source_extension,
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        self._records[worker_id] = record
        if persistent:
            self._persistent.add(worker_id)

        async def _emit(event_type: str, payload: dict[str, object]) -> None:
            record.last_event = event_type
            await self._bus.publish(
                EventEnvelope.create(
                    event_type=event_type,
                    source_extension=source_extension,
                    execution_id=worker_id,
                    payload=dict(payload),
                )
            )

        def _finish(status: str, error: str = "") -> None:
            record.status = status
            record.error = error
            record.finished_at = datetime.now(timezone.utc)
            self._history.append(record)

        async def _runner() -> object:
            await _emit("runtime.worker.started", {"name": name, "worker_id": worker_id})
            try:
                result = await worker(_emit)
                _finish("completed")
                await _emit(
                    "runtime.worker.completed",
                    {"name": name, "worker_id": worker_id, "result": result},
                )
                return result
            except asyncio.CancelledError:
                _finish("cancelled")
                await _emit(
                    "runtime.worker.cancelled",
                    {"name": name, "worker_id": worker_id},
                )
                raise
            except Exception as exc:
                _log.exception("runtime worker %s failed", worker_id)
                _finish("failed", error=f"{type(exc).__name__}: {exc}")
                await _emit(
                    "runtime.worker.failed",
                    {
                        "name": name,
                        "worker_id": worker_id,
                        "error": str(exc),
                        "error_type": type(exc).__name__,
                    },
                )
                raise
            finally:
                self._tasks.pop(worker_id, None)
                self._records.pop(worker_id, None)
                self._persistent.discard(worker_id)

        self._tasks[worker_id] = asyncio.create_task(_runner(), name=f"brave-worker-{name}")
        return worker_id

    async def cancel(self, worker_id: str) -> bool:
        task = self._tasks.get(worker_id)
        if task is None:
            return False
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        record = self._records.pop(worker_id, None)
        if record is not None:
            record.status = "cancelled"
            record.finished_at = datetime.now(timezone.utc)
            self._history.append(record)
            await self._bus.publish(
                EventEnvelope.create(
                    event_type="runtime.worker.cancelled",
                    source_extension=record.source_extension,
                    execution_id=worker_id,
                    payload={"name": record.name, "worker_id": worker_id},
                )
            )
        return True

    def snapshot(self) -> list[WorkerRecord]:
        """Return active workers first, then recently finished workers, newest first."""
        active = sorted(self._records.values(), key=lambda record: record.started_at)
        finished = list(reversed(self._history))
        return [*active, *finished]

    def is_running(self, worker_id: str) -> bool:
        task = self._tasks.get(worker_id)
        if task is None:
            return False
        return not task.done()

    def running_count(self) -> int:
        return len(self._busy_tasks())

    async def wait_for_idle(self) -> None:
        while True:
            running = self._busy_tasks()
            if not running:
                return
            await asyncio.gather(*running, return_exceptions=True)

    def _busy_tasks(self) -> list[asyncio.Task[object]]:
        """Return unfinished non-persistent workers. Persistent services never block idle."""
        return [
            task
            for worker_id, task in self._tasks.items()
            if worker_id not in self._persistent and not task.done()
        ]
