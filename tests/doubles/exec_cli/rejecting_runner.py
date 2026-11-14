from __future__ import annotations

from typing import Any

from doubles.exec_cli.fake_engine import FakeEngine


class RejectingRunner:
    def start_platform(self, *_args: Any, **_kwargs: Any) -> FakeEngine:
        raise ValueError("master key mode 'env' requires BRAVE_MASTER_KEY to be set. fix: export it")
