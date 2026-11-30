"""Copilot model cache: time to live, per-model reasoning levels, and unreadable files."""

from pathlib import Path

from brave_harness_copilot.brave_harness_copilot_model_cache import CopilotModelCache

_CARDS = [{"id": "auto", "name": "Auto"}]


def test_cached_models_expire_after_the_time_to_live(tmp_path: Path) -> None:
    now = [1000.0]
    cache = CopilotModelCache(tmp_path / "cache.json", ttl_seconds=60, clock=lambda: now[0])
    cache.save_models(_CARDS)

    now[0] = 1060.0
    assert cache.cached_models() == tuple(_CARDS)

    now[0] = 1061.0
    assert cache.cached_models() is None


def test_reasoning_levels_are_kept_per_model(tmp_path: Path) -> None:
    cache = CopilotModelCache(tmp_path / "cache.json", ttl_seconds=60)
    cache.save_efforts("big", ["low", "high"])
    cache.save_efforts("small", [])

    assert cache.cached_efforts("big") == ("low", "high")
    assert cache.cached_efforts("small") == ()
    assert cache.cached_efforts("unknown") is None


def test_zero_time_to_live_turns_the_cache_off(tmp_path: Path) -> None:
    cache = CopilotModelCache(tmp_path / "cache.json", ttl_seconds=0)
    cache.save_models(_CARDS)

    assert cache.cached_models() is None


def test_unreadable_file_is_ignored_with_a_warning_and_replaced_by_the_next_save(
    tmp_path: Path, caplog
) -> None:
    path = tmp_path / "cache.json"
    path.write_text("not json", encoding="utf-8")
    cache = CopilotModelCache(path, ttl_seconds=60)

    assert cache.cached_models() is None
    assert "cannot be read" in caplog.text

    cache.save_models(_CARDS)
    assert cache.cached_models() == tuple(_CARDS)
