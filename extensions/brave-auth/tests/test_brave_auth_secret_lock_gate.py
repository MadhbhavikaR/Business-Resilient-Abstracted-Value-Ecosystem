"""Tests for the auth secrets-lock blocking helper."""

from brave_auth.brave_auth_secret_lock_gate import SECRETS_LOCKED_REASON, AuthSecretLockGate
from brave_core_sdk.blocking_gate import SECRETS_LOCKED_KIND, BlockingGate
from fakes.store import Store


def _gate() -> BlockingGate:
    return BlockingGate(publish=lambda _output: None)


def test_block_if_locked_opens_event_when_store_is_locked() -> None:
    gate = _gate()

    event = AuthSecretLockGate(gate, Store(unlocked=False)).block_if_locked()

    assert event is not None
    assert event.kind == SECRETS_LOCKED_KIND
    assert event.reason == SECRETS_LOCKED_REASON
    assert gate.is_blocked(SECRETS_LOCKED_KIND)


def test_block_if_locked_does_nothing_when_store_is_unlocked() -> None:
    gate = _gate()

    assert AuthSecretLockGate(gate, Store(unlocked=True)).block_if_locked() is None
    assert not gate.is_blocked()


def test_block_if_locked_is_noop_without_gate_or_store() -> None:
    assert AuthSecretLockGate(None, Store(unlocked=False)).block_if_locked() is None
    assert AuthSecretLockGate(_gate(), None).block_if_locked() is None


def test_on_unlocked_closes_secrets_lock_event() -> None:
    gate = _gate()
    helper = AuthSecretLockGate(gate, Store(unlocked=False))
    helper.block_if_locked()

    assert helper.on_unlocked() == 1
    assert not gate.is_blocked(SECRETS_LOCKED_KIND)


def test_on_unlocked_is_noop_without_gate() -> None:
    assert AuthSecretLockGate(None, Store(unlocked=False)).on_unlocked() == 0
