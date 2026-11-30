from __future__ import annotations

import os
import time
from pathlib import Path

from brave_harness_copilot.brave_harness_copilot_handoff_store import CopilotHandoffStore

_DAY = 86400


def test_prune_deletes_only_handoffs_older_than_retention(tmp_path: Path) -> None:
    old = tmp_path / "copilot-old.md"
    recent = tmp_path / "copilot-recent.md"
    unrelated = tmp_path / "notes.md"
    for path in (old, recent, unrelated):
        path.write_text("x", encoding="utf-8")
    thirty_one_days_ago = time.time() - 31 * _DAY
    os.utime(old, (thirty_one_days_ago, thirty_one_days_ago))
    os.utime(unrelated, (thirty_one_days_ago, thirty_one_days_ago))

    deleted = CopilotHandoffStore(tmp_path, retention_days=30).prune()

    assert deleted == [old]
    assert recent.exists()
    assert unrelated.exists()
