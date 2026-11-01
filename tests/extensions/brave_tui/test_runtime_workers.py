"""Tests for runtime worker spawn, progress events, and cancellation."""

import asyncio

from tui_runtime_pkg.tui_runtime import TuiRuntime


def test_runtime_worker_spawn_emits_progress_and_completion(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    events: list[str] = []
    runtime.event_bus.subscribe("*", lambda envelope: events.append(envelope.event_type))

    async def _scenario() -> None:
        async def worker(emit):
            await emit("runtime.worker.progress", {"pct": 10})
            await emit("runtime.worker.log", {"message": "step"})
            await asyncio.sleep(0)
            return {"done": True}

        worker_id = runtime.extension_sdk().runtime.spawn("job", "ext-a", worker)
        while runtime.extension_sdk().runtime.is_running(worker_id):
            await asyncio.sleep(0.01)

    asyncio.run(_scenario())
    assert "runtime.worker.started" in events
    assert "runtime.worker.progress" in events
    assert "runtime.worker.completed" in events


def test_runtime_worker_cancel_path(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    events: list[str] = []
    runtime.event_bus.subscribe("*", lambda envelope: events.append(envelope.event_type))

    async def _scenario() -> None:
        async def worker(_emit):
            await asyncio.sleep(2)
            return {"done": True}

        worker_id = runtime.extension_sdk().runtime.spawn("slow", "ext-a", worker)
        cancelled = await runtime.extension_sdk().runtime.cancel(worker_id)
        assert cancelled is True

    asyncio.run(_scenario())
    assert "runtime.worker.cancelled" in events
