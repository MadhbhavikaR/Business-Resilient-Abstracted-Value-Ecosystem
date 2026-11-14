"""Regression tests for the component-playground generic samples."""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path

import pytest
from textual.widgets import Checkbox, Log, OptionList

from doubles.extensions.interactive_host import InteractiveHost
from doubles.extensions.sample_host import SampleHost

REPO = Path(__file__).resolve().parents[2]
SRC_DIR = REPO / "examples" / "extensions" / "component-playground" / "src"


def _load_samples() -> dict[str, str]:
    return _load_sample_module().GENERIC_COMPONENT_SAMPLES


def _load_variants() -> dict[str, str]:
    return _load_sample_module().GENERIC_VARIANT_SAMPLES


def _load_sample_module():
    module_path = SRC_DIR / "component_playground" / "component_samples.py"
    spec = importlib.util.spec_from_file_location("component_samples_under_test", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_command_palette_sample_lists_its_commands() -> None:
    markup = _load_samples()["command-palette"]

    async def _scenario() -> None:
        app = SampleHost(markup)
        async with app.run_test() as pilot:
            await pilot.pause()
            options = app.query_one("#command-palette-sample-options", OptionList)
            assert options.option_count == 3

    asyncio.run(_scenario())


def test_log_viewer_sample_writes_its_lines() -> None:
    markup = _load_samples()["log-viewer"]

    async def _scenario() -> None:
        app = SampleHost(markup)
        async with app.run_test() as pilot:
            await pilot.pause()
            log = app.query_one("#log-viewer-sample", Log)
            assert len(log.lines) == 3
            assert "[warn] Cache is cold" in log.lines[-1]

    asyncio.run(_scenario())


def test_checkbox_sample_has_a_visible_label() -> None:
    async def _scenario() -> str:
        app = SampleHost(_load_samples()["checkbox"])
        async with app.run_test() as pilot:
            await pilot.pause()
            return str(app.query_one("#checkbox-sample", Checkbox).label)

    assert "I accept the terms" in asyncio.run(_scenario())


def test_switch_sample_has_a_visible_label() -> None:
    async def _scenario() -> str:
        app = SampleHost(_load_samples()["switch"])
        async with app.run_test() as pilot:
            await pilot.pause()
            return str(app.query_one("#switch-sample-label").render())

    assert asyncio.run(_scenario()) == "Send notifications"


@pytest.mark.parametrize("component", sorted(_load_samples()))
def test_every_variant_differs_from_its_baseline(component: str) -> None:
    samples = _load_samples()
    variants = _load_variants()
    assert component in variants
    assert variants[component] != samples[component]
    assert f"{component}-variant" in variants[component]


@pytest.mark.parametrize("component", sorted(_load_samples()))
def test_every_variant_mounts_in_the_live_host(component: str) -> None:
    markup = _load_variants()[component]

    async def _scenario() -> None:
        app = SampleHost(markup)
        async with app.run_test() as pilot:
            await pilot.pause()

    asyncio.run(_scenario())


def _load_handler_class():
    module_path = SRC_DIR / "component_playground" / "sample_interactions.py"
    spec = importlib.util.spec_from_file_location("sample_interactions_under_test", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SampleInteractionHandler


def _click_sample(selector: str, component: str) -> list[str]:
    """Click one sample three times and return the text seen after each click."""
    samples = _load_samples()
    seen: list[str] = []

    async def _scenario() -> None:
        app = InteractiveHost(samples[component], _load_handler_class())
        async with app.run_test() as pilot:
            await pilot.pause()
            for _ in range(3):
                await pilot.click(selector)
                await pilot.pause()
                seen.append(str(app.query_one(selector).render()))

    asyncio.run(_scenario())
    return seen


def test_status_sample_cycles_icon_and_label_on_click() -> None:
    seen = _click_sample("#status-sample", "status")
    assert seen == ["⟳ Busy", "✖ Failed", "✔ Ready"]


def test_badge_sample_changes_label_on_click() -> None:
    seen = _click_sample("#badge-sample", "badge")
    assert seen == ["Updated", "Archived", "New"]


def test_toast_sample_changes_message_on_click() -> None:
    seen = _click_sample("#toast-sample", "toast")
    assert seen == ["Syncing…", "Synced", "Saved"]


def test_command_palette_sample_reports_the_selected_command() -> None:
    async def _scenario() -> str:
        app = InteractiveHost(_load_samples()["command-palette"], _load_handler_class())
        async with app.run_test() as pilot:
            await pilot.pause()
            app.query_one("#command-palette-sample-options", OptionList).focus()
            await pilot.press("down")
            await pilot.press("enter")
            await pilot.pause()
            return str(app.query_one("#command-palette-sample-message").render())

    assert asyncio.run(_scenario()) == "Selected command: sync"


def test_button_sample_toggles_message_on_click() -> None:
    async def _scenario() -> list[str]:
        app = InteractiveHost(_load_samples()["button"], _load_handler_class())
        seen: list[str] = []
        async with app.run_test() as pilot:
            await pilot.pause()
            for _ in range(2):
                await pilot.click("#button-sample")
                await pilot.pause(0.3)
                seen.append(str(app.query_one("#button-sample-message").render()))
        return seen

    assert asyncio.run(_scenario()) == [
        "Message shown. Press Run to hide it.",
        "Press Run to show the message.",
    ]
