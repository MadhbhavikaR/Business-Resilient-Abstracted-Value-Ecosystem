"""Tests for runtime worker spawn, progress events, and cancellation."""

import asyncio

from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime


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


def test_snapshot_tracks_running_then_completed_worker(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    workers = runtime.runtime_workers
    seen_running: list[str] = []

    async def _scenario() -> None:
        release = asyncio.Event()

        async def worker(_emit):
            await release.wait()
            return {"done": True}

        worker_id = workers.spawn("job", "ext-a", worker)
        await asyncio.sleep(0)
        seen_running.extend(r.status for r in workers.snapshot() if r.worker_id == worker_id)
        release.set()
        await workers.wait_for_idle()

    asyncio.run(_scenario())
    assert seen_running == ["running"]
    finished = [r for r in workers.snapshot() if r.name == "job"]
    assert len(finished) == 1
    assert finished[0].status == "completed"
    assert finished[0].source_extension == "ext-a"
    assert finished[0].last_event == "runtime.worker.completed"
    assert finished[0].finished_at is not None


def test_persistent_worker_does_not_block_idle(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    workers = runtime.runtime_workers

    async def _scenario() -> None:
        async def service(_emit):
            while True:
                await asyncio.sleep(0.01)

        async def job(_emit):
            await asyncio.sleep(0.01)

        workers.spawn("purge", "terminal", service, persistent=True)
        workers.spawn("job", "ext-a", job)
        assert workers.running_count() == 1
        await asyncio.wait_for(workers.wait_for_idle(), timeout=2)
        assert workers.running_count() == 0
        await workers.cancel(next(r.worker_id for r in workers.snapshot() if r.name == "purge"))

    asyncio.run(_scenario())


def test_snapshot_records_failed_worker_error(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    workers = runtime.runtime_workers

    async def _scenario() -> None:
        async def worker(_emit):
            raise ValueError("boom")

        workers.spawn("bad", "ext-b", worker)
        await workers.wait_for_idle()

    asyncio.run(_scenario())
    failed = [r for r in workers.snapshot() if r.name == "bad"]
    assert failed[0].status == "failed"
    assert failed[0].error == "ValueError: boom"


def test_status_threads_command_renders_worker_table(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    assert "/status:threads" in set(runtime.commands.all())

    async def _scenario() -> str:
        async def worker(_emit):
            await asyncio.sleep(0)

        runtime.runtime_workers.spawn("table-job", "ext-c", worker)
        await runtime.runtime_workers.wait_for_idle()
        return runtime._status_threads()

    output = asyncio.run(_scenario())
    header = output.splitlines()[0]
    for column in ("SOURCE", "STATUS", "THREAD ID", "NAME", "ELAPSED", "LAST EVENT"):
        assert column in header
    assert "ext-c" in output
    assert "table-job" in output
    assert "completed" in output
    assert "runtime worker(s)" in output


def test_status_threads_command_sends_table_to_output_panel(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})

    class _PanelAppStub:
        def __init__(self) -> None:
            self.blocks = []

        def append_bottom_panel(self, block) -> None:
            self.blocks.append(block)

    app = _PanelAppStub()
    runtime._active_app = app

    footer = runtime._show_status_threads()

    assert footer == "threads shown in output panel"
    assert len(app.blocks) == 1
    assert app.blocks[0].header == "/status:threads"
    assert "SOURCE" in app.blocks[0].body
    assert "os-thread" in app.blocks[0].body
