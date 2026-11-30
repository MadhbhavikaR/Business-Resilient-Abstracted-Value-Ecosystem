"""Tests for artifact storage and cleanup lifecycle."""

from pathlib import Path

import brave_tui.tui_state.brave_tui_artifacts as artifacts_module
from brave_tui.tui_state.brave_tui_artifacts import ArtifactStore


def test_artifact_create_list_promote_and_cleanup(tmp_path):
    store = ArtifactStore(tmp_path)
    artifact_id = store.create("wf-1", "output.json", b"{}")

    assert artifact_id in store.list_ids("wf-1")
    promoted = store.promote("wf-1", artifact_id, target_name="wf-1.json")
    assert promoted == Path(tmp_path) / "cache" / "artifacts" / "wf-1.json"
    assert promoted.read_bytes() == b"{}"

    assert store.cleanup("wf-1") is True
    assert store.list_ids("wf-1") == []


def test_cleanup_debt_retries_after_failure(tmp_path, monkeypatch):
    store = ArtifactStore(tmp_path)
    store.create("wf-1", "tmp.bin", b"abc")
    original_rmtree = artifacts_module.shutil.rmtree
    calls = {"count": 0}

    def flaky_rmtree(path):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError("busy")
        return original_rmtree(path)

    monkeypatch.setattr(artifacts_module.shutil, "rmtree", flaky_rmtree)

    assert store.cleanup("wf-1") is False
    assert len(store.cleanup_debt()) == 1
    assert store.retry_cleanup_debt() == 1
    assert store.cleanup_debt() == []
