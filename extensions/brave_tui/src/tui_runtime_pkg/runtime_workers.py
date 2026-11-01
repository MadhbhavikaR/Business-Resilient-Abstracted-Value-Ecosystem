"""Runtime worker spawn and cancellation manager."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from uuid import uuid4

from tui_events.event_bus import EventBus
from tui_events.event_envelope import EventEnvelope

WorkerFunc = Callable[[Callable[[str, dict[str, object]], Awaitable[None]]], Awaitable[object]]

_log = logging.getLogger(__name__)


class RuntimeWorkerManager:
    """Runs async jobs and emits lifecycle/progress events to the bus."""

    def __init__(self, event_bus: EventBus) -> None:
        self._bus = event_bus
        self._tasks: dict[str, asyncio.Task[object]] = {}
        self._meta: dict[str, dict[str, str]] = {}

    def spawn(self, name: str, source_extension: str, worker: WorkerFunc) -> str:
        worker_id = str(uuid4())
        self._meta[worker_id] = {"name": name, "source_extension": source_extension}

        async def _emit(event_type: str, payload: dict[str, object]) -> None:
            await self._bus.publish(
                EventEnvelope.create(
                    event_type=event_type,
                    source_extension=source_extension,
                    execution_id=worker_id,
                    payload=dict(payload),
                )
            )

        async def _runner() -> object:
            await _emit("runtime.worker.started", {"name": name, "worker_id": worker_id})
            try:
                result = await worker(_emit)
                await _emit(
                    "runtime.worker.completed",
                    {"name": name, "worker_id": worker_id, "result": result},
                )
                return result
            except asyncio.CancelledError:
                await _emit(
                    "runtime.worker.cancelled",
                    {"name": name, "worker_id": worker_id},
                )
                raise
            except Exception as exc:  # noqa: BLE001 - runtime boundary
                _log.exception("runtime worker %s failed", worker_id)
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
                self._meta.pop(worker_id, None)

        self._tasks[worker_id] = asyncio.create_task(_runner())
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
        if worker_id in self._meta:
            meta = self._meta[worker_id]
            await self._bus.publish(
                EventEnvelope.create(
                    event_type="runtime.worker.cancelled",
                    source_extension=meta["source_extension"],
                    execution_id=worker_id,
                    payload={"name": meta["name"], "worker_id": worker_id},
                )
            )
            self._meta.pop(worker_id, None)
        return True

    def is_running(self, worker_id: str) -> bool:
        task = self._tasks.get(worker_id)
        if task is None:
            return False
        return not task.done()

    def running_count(self) -> int:
        return sum(1 for task in self._tasks.values() if not task.done())

    async def wait_for_idle(self) -> None:
        while True:
            running = [task for task in self._tasks.values() if not task.done()]
            if not running:
                return
            await asyncio.gather(*running, return_exceptions=True)
