"""Plain-text table renderer for the /status:threads command."""

from __future__ import annotations

import threading
from datetime import datetime

from brave_tui.tui_runtime_pkg.brave_tui_worker_record import WorkerRecord

_HEADERS = (
    "SOURCE",
    "STATUS",
    "THREAD ID",
    "NAME",
    "STARTED (UTC)",
    "ELAPSED",
    "LAST EVENT",
    "ERROR",
)
_ERROR_WIDTH = 60


def render_thread_status(
    workers: list[WorkerRecord],
    os_threads: list[threading.Thread],
    now: datetime,
) -> str:
    """Render runtime workers and OS threads as one aligned table.

    Args:
        workers: Records from the runtime worker manager, active first.
        os_threads: Live Python threads from ``threading.enumerate()``.
        now: Reference time used to compute elapsed time for running workers.

    Returns:
        Table text with a header row, one row per thread, and a summary line.

    """
    rows: list[tuple[str, ...]] = [_worker_row(record, now) for record in workers]
    rows.extend(_os_thread_row(thread) for thread in os_threads)
    if not rows:
        return "no threads"
    widths = [max(len(header), *(len(row[index]) for row in rows)) for index, header in enumerate(_HEADERS)]
    lines = [_format_row(_HEADERS, widths), _format_row(tuple("-" * w for w in widths), widths)]
    lines.extend(_format_row(row, widths) for row in rows)
    running = sum(1 for record in workers if record.status == "running")
    lines.append(f"{len(workers)} runtime worker(s) ({running} running), {len(os_threads)} OS thread(s)")
    return "\n".join(lines)


def _worker_row(record: WorkerRecord, now: datetime) -> tuple[str, ...]:
    return (
        record.source_extension,
        record.status,
        record.worker_id[:8],
        record.name,
        record.started_at.strftime("%Y-%m-%d %H:%M:%S"),
        f"{record.elapsed_seconds(now):.1f}s",
        record.last_event,
        _truncate(record.error),
    )


def _os_thread_row(thread: threading.Thread) -> tuple[str, ...]:
    state = "daemon" if thread.daemon else "alive"
    return ("os-thread", state, f"os:{thread.ident}", thread.name, "-", "-", "-", "-")


def _truncate(text: str) -> str:
    if len(text) <= _ERROR_WIDTH:
        return text or "-"
    return text[: _ERROR_WIDTH - 3] + "..."


def _format_row(row: tuple[str, ...], widths: list[int]) -> str:
    return "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip()
