"""Tests for the engine execution context."""

from brave.core.bus import Bus
from brave.core.config import Config
from brave.core.extensions import ExtensionContract
from brave.engine import EngineContext


def _context() -> EngineContext:
    return EngineContext(
        name="demo",
        config=Config(values={"extensions.demo.times": 2}, sources={}),
        bus=Bus(),
    )


def test_context_holds_name_config_and_bus():
    context = _context()
    assert context.name == "demo"
    assert context.config.get("extensions.demo.times") == 2
    assert isinstance(context.bus, Bus)


def test_context_is_immutable():
    context = _context()
    try:
        context.name = "other"  # type: ignore[misc]
    except Exception as exc:
        assert type(exc).__name__ in ("FrozenInstanceError", "DataError")
    else:
        raise AssertionError("frozen dataclass accepted assignment")


def test_default_run_returns_empty_list():
    class StubExtension(ExtensionContract):
        def __init__(self) -> None:
            super().__init__(name="stub")

    assert StubExtension().run(_context()) == []
