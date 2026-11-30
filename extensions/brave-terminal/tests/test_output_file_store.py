"""Full-output files for truncated command output."""

from __future__ import annotations


from doubles.extensions.brave_terminal.fake_clock import FakeClock
from brave_terminal.brave_terminal_output_file_store import OutputFileStore


def test_save_writes_command_header_and_output() -> None:
    store = OutputFileStore(ttl_seconds=60)

    path = store.save("seq 3", "1\n2\n3")
    try:
        assert path.read_text(encoding="utf-8") == "> seq 3\n1\n2\n3\n"
        assert path.name.startswith("brave-terminal-")
        assert path.suffix == ".log"
    finally:
        path.unlink(missing_ok=True)


def test_purge_deletes_only_expired_files() -> None:
    clock = FakeClock()
    store = OutputFileStore(ttl_seconds=10, clock=clock)
    old = store.save("old", "a")
    clock.now = 5.0
    fresh = store.save("fresh", "b")
    try:
        clock.now = 10.5
        store.purge_expired()

        assert not old.exists()
        assert fresh.exists()
    finally:
        fresh.unlink(missing_ok=True)


def test_purge_tolerates_files_already_removed() -> None:
    clock = FakeClock()
    store = OutputFileStore(ttl_seconds=1, clock=clock)
    path = store.save("cmd", "x")
    path.unlink()
    clock.now = 2.0

    store.purge_expired()
