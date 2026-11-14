from __future__ import annotations

from typing import Any

from doubles.exec_cli.fake_engine import FakeEngine


class MissingSourceRunner:
    def start_platform(self, *_args: Any, **_kwargs: Any) -> FakeEngine:
        raise FileNotFoundError("extension source path does not exist: /nope")
