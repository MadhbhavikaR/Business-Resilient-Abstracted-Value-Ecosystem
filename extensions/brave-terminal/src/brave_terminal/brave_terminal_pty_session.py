"""POSIX pseudo-terminal session that runs one interactive program and renders its screen.

Only import this module on POSIX. It uses ``pty`` and ``termios``.
"""

from __future__ import annotations

import fcntl
import functools
import logging
import os
import pty
import queue
import signal
import struct
import subprocess
import termios
import threading
from collections.abc import Sequence

import pyte
from rich.style import Style
from rich.text import Text

_LOGGER = logging.getLogger("brave.terminal")
_READ_CHUNK = 4096
_KILL_GRACE_SECONDS = 2.0
_STYLE_CACHE_SIZE = 512
_BASE_COLORS = frozenset({"black", "red", "green", "brown", "blue", "magenta", "cyan", "white"})


class PtySession:
    """Runs ``argv`` on a pseudo-terminal and keeps a pyte screen of its output.

    The child runs in its own session so that ``stop`` can signal its whole process group.
    The child does not get a controlling terminal. Ctrl+C is sent as a raw byte, which
    raw-mode programs such as pi read as a key.

    ``write`` never blocks the caller. A writer thread delivers queued bytes to the child.
    ``version`` changes whenever the screen changes, so callers can skip redundant snapshots.
    """

    def __init__(self, argv: Sequence[str], *, rows: int = 24, cols: int = 80) -> None:
        self._lock = threading.Lock()
        self._screen = pyte.Screen(cols, rows)
        self._stream = pyte.ByteStream(self._screen)
        self._version = 0
        self._snapshot_cache: tuple[int, Text] | None = None
        self._master, slave = pty.openpty()
        self._stopped = False
        self._writes: queue.SimpleQueue[bytes | None] = queue.SimpleQueue()
        _set_window_size(self._master, rows, cols)
        env = {**os.environ, "TERM": "xterm-256color"}
        try:
            # argv comes from the configured shell and is run without a shell (shell=False).
            self._proc = subprocess.Popen(
                list(argv),
                stdin=slave,
                stdout=slave,
                stderr=slave,
                start_new_session=True,
                close_fds=True,
                env=env,
            )
        except OSError:
            os.close(self._master)
            raise
        finally:
            os.close(slave)
        self._reader = threading.Thread(target=self._read_loop, name="pty-reader", daemon=True)
        self._reader.start()
        self._writer = threading.Thread(target=self._write_loop, name="pty-writer", daemon=True)
        self._writer.start()

    @property
    def is_running(self) -> bool:
        return self._proc.poll() is None

    @property
    def exit_code(self) -> int | None:
        return self._proc.poll()

    @property
    def version(self) -> int:
        """Increases each time the screen changes."""
        with self._lock:
            return self._version

    def write(self, data: bytes) -> None:
        """Queue ``data`` for the child. Returns at once and never blocks the caller."""
        if self._stopped or not self.is_running:
            return
        self._writes.put(data)

    def resize(self, rows: int, cols: int) -> None:
        if rows <= 0 or cols <= 0:
            return
        with self._lock:
            if (rows, cols) == (self._screen.lines, self._screen.columns):
                return
            self._screen.resize(rows, cols)
            self._version += 1
        if not self._stopped:
            _set_window_size(self._master, rows, cols)

    def snapshot(self) -> Text:
        """Return the current screen as styled text, one row per line.

        The result is cached per screen version, so unchanged screens cost nothing.
        """
        with self._lock:
            if self._snapshot_cache is not None and self._snapshot_cache[0] == self._version:
                return self._snapshot_cache[1]
            cursor = self._screen.cursor
            rows = [
                _render_row(self._screen.buffer[y], self._screen.columns, y, cursor)
                for y in range(self._screen.lines)
            ]
            text = Text("\n").join(rows)
            self._snapshot_cache = (self._version, text)
            return text

    def stop(self) -> None:
        """Terminate the child process group and close the terminal. Safe to call twice."""
        if self._stopped:
            return
        self._stopped = True
        if self._proc.poll() is None:
            _signal_group(self._proc.pid, signal.SIGTERM)
            try:
                self._proc.wait(timeout=_KILL_GRACE_SECONDS)
            except subprocess.TimeoutExpired:
                _signal_group(self._proc.pid, signal.SIGKILL)
                self._proc.wait()
        self._writes.put(None)
        self._writer.join(timeout=_KILL_GRACE_SECONDS)
        self._reader.join(timeout=_KILL_GRACE_SECONDS)
        os.close(self._master)

    def _read_loop(self) -> None:
        while True:
            try:
                data = os.read(self._master, _READ_CHUNK)
            except OSError:
                break
            if not data:
                break
            with self._lock:
                self._stream.feed(data)
                self._version += 1

    def _write_loop(self) -> None:
        while True:
            data = self._writes.get()
            if data is None:
                break
            try:
                view = memoryview(data)
                while view:
                    view = view[os.write(self._master, view) :]
            except OSError as error:
                _LOGGER.debug("pty write failed: %s", error)
                break


def _set_window_size(fd: int, rows: int, cols: int) -> None:
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


def _signal_group(pgid: int, sig: signal.Signals) -> None:
    try:
        os.killpg(pgid, sig)
    except ProcessLookupError:
        return


def _render_row(row, columns: int, y: int, cursor) -> Text:
    """Render one row. Adjacent cells with the same style are appended as one run."""
    text = Text(no_wrap=True, end="")
    cursor_x = cursor.x if not cursor.hidden and y == cursor.y else -1
    run: list[str] = []
    run_key: tuple | None = None
    for x in range(columns):
        char = row[x]
        if not char.data:
            continue
        key = _style_key(char, reverse=x == cursor_x)
        if key != run_key:
            if run and run_key is not None:
                text.append("".join(run), _style_for(*run_key))
            run = []
            run_key = key
        run.append(char.data)
    if run and run_key is not None:
        text.append("".join(run), _style_for(*run_key))
    return text


def _style_key(char, *, reverse: bool) -> tuple:
    return (
        char.fg,
        char.bg,
        char.bold,
        char.italics,
        char.underscore,
        char.strikethrough,
        char.reverse or reverse,
    )


@functools.lru_cache(maxsize=_STYLE_CACHE_SIZE)
def _style_for(
    fg: str,
    bg: str,
    bold: bool,
    italics: bool,
    underscore: bool,
    strikethrough: bool,
    reverse: bool,
) -> Style:
    return Style(
        color=_color(fg),
        bgcolor=_color(bg),
        bold=bold,
        italic=italics,
        underline=underscore,
        strike=strikethrough,
        reverse=reverse,
    )


def _color(name: str) -> str | None:
    """Map a pyte colour name to a Rich colour. Unknown names use the terminal default."""
    if name == "default":
        return None
    if len(name) == 6 and all(c in "0123456789abcdefABCDEF" for c in name):
        return f"#{name}"
    if name.startswith("bright") and name[6:] in _BASE_COLORS:
        return f"bright_{name[6:]}"
    if name == "brown":
        return "yellow"
    if name in _BASE_COLORS:
        return name
    return None
