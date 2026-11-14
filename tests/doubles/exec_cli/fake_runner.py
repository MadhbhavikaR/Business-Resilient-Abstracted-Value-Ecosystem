from __future__ import annotations

from doubles.exec_cli.fake_engine import FakeEngine


class FakeRunner:
    def __init__(self, engine: FakeEngine) -> None:
        self.engine = engine

    def start_platform(
        self,
        extension_paths: list[str],
        config_files: list[str] | None = None,
        environ: dict[str, str] | None = None,
        master_key_mode: str = "auto",
        log_level: str | None = None,
    ) -> FakeEngine:
        self.log_level = log_level
        return self.engine
