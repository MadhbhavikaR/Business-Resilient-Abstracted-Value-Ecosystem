from __future__ import annotations

from typing import Any

from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError
from doubles.exec_cli.fake_engine import FakeEngine


class MissingDependencyRunner:
    def start_platform(self, *_args: Any, **_kwargs: Any) -> FakeEngine:
        raise ExtensionNotFoundError("extension 'x' requires 'y' but it was not discovered")
