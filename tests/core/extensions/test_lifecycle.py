"""Tests for the extension lifecycle state machine."""

import pytest

from brave.core.extensions import ExtensionContract, ExtensionLifecycle
from brave.core.extensions.lifecycle import (
    STATE_ACTIVE,
    STATE_INITIALIZED,
    STATE_LOADED,
    STATE_STOPPED,
)
from brave.core.exceptions import ExtensionNotFoundError


class RecordingExtension(ExtensionContract):
    def __init__(self, name="rec", fail_hook=None):
        super().__init__(name)
        self.calls: list[tuple] = []
        self.fail_hook = fail_hook

    def _record(self, hook, *args):
        if self.fail_hook == hook:
            raise RuntimeError(f"{hook} failed")
        self.calls.append((hook,) + args)

    def on_initialize(self, config=None):
        self._record("initialize", config)

    def on_activate(self):
        self._record("activate")

    def on_stop(self):
        self._record("stop")


def test_register_starts_in_loaded_state():
    lifecycle = ExtensionLifecycle()
    ext = RecordingExtension()
    lifecycle.register(ext)
    assert lifecycle.state_of("rec") == STATE_LOADED


def test_full_lifecycle_path_invokes_hooks():
    lifecycle = ExtensionLifecycle()
    ext = RecordingExtension()
    lifecycle.register(ext)
    lifecycle.initialize(ext, {"k": 1})
    assert lifecycle.state_of("rec") == STATE_INITIALIZED
    lifecycle.activate(ext)
    assert lifecycle.state_of("rec") == STATE_ACTIVE
    lifecycle.stop(ext)
    assert lifecycle.state_of("rec") == STATE_STOPPED
    assert ext.calls == [("initialize", {"k": 1}), ("activate",), ("stop",)]


def test_register_rejects_duplicates_and_non_contracts():
    lifecycle = ExtensionLifecycle()
    lifecycle.register(RecordingExtension())
    with pytest.raises(ValueError, match="already registered"):
        lifecycle.register(RecordingExtension())
    with pytest.raises(TypeError, match="ExtensionContract"):
        lifecycle.register("not an extension")  # type: ignore[arg-type]


def test_unknown_extension_raises():
    lifecycle = ExtensionLifecycle()
    ext = RecordingExtension(name="ghost")
    with pytest.raises(ExtensionNotFoundError, match="not registered"):
        lifecycle.initialize(ext)
    with pytest.raises(ExtensionNotFoundError, match="not registered"):
        lifecycle.state_of("ghost")


def test_invalid_transitions_raise_value_error():
    cases = [
        (lambda lc, e: lc.activate(e), "activate before initialize"),  # loaded -> active
        (lambda lc, e: lc.stop(e), "stop from loaded"),  # loaded -> stopped
    ]
    for transition, label in cases:
        lifecycle = ExtensionLifecycle()
        ext = RecordingExtension(name=label)
        lifecycle.register(ext)
        with pytest.raises(ValueError, match="cannot transition"):
            transition(lifecycle, ext)


def test_reinitialize_not_allowed():
    lifecycle = ExtensionLifecycle()
    ext = RecordingExtension()
    lifecycle.register(ext)
    lifecycle.initialize(ext)
    with pytest.raises(ValueError, match="'initialized' to 'initialized'"):
        lifecycle.initialize(ext)


def test_no_transitions_after_stop():
    lifecycle = ExtensionLifecycle()
    ext = RecordingExtension()
    lifecycle.register(ext)
    lifecycle.initialize(ext)
    lifecycle.stop(ext)
    with pytest.raises(ValueError, match="cannot transition"):
        lifecycle.initialize(ext)


def test_failed_hook_leaves_state_unchanged_and_is_retryable():
    lifecycle = ExtensionLifecycle()
    ext = RecordingExtension(fail_hook="initialize")
    lifecycle.register(ext)
    with pytest.raises(RuntimeError, match="initialize failed"):
        lifecycle.initialize(ext)
    assert lifecycle.state_of("rec") == STATE_LOADED
    ext.fail_hook = None
    lifecycle.initialize(ext)
    assert lifecycle.state_of("rec") == STATE_INITIALIZED


def test_states_returns_copy():
    lifecycle = ExtensionLifecycle()
    ext = RecordingExtension()
    lifecycle.register(ext)
    snapshot = lifecycle.states
    snapshot["rec"] = "bogus"
    assert lifecycle.state_of("rec") == STATE_LOADED
