"""Stage-1 coverage for BRAVE TUI SDK form and selection controls."""

from __future__ import annotations

import asyncio
import json

from textual.widgets import Checkbox, Input, RadioButton, RadioSet, Select, Static, Switch, TextArea

from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.events.ui_event import UIEvent


class _StageOneFormApp(BraveApp):
    markup = """
<form
  id="profile-form"
  onsubmit="profile.submit"
  onreset="profile.reset"
  oninvalid="profile.invalid"
>
  <label for="accept">Accept terms</label>
  <checkbox id="accept" name="accept" onchange="accept.changed" required>Accept</checkbox>
      <radio-group id="plan" name="plan" onchange="plan.changed" required>
        <radio id="plan-basic" value="basic" checked>Basic</radio>
        <radio id="plan-pro" value="pro">Pro</radio>
      </radio-group>
      <select id="region" name="region" onchange="region.changed" required>
        <option value="us" selected>US</option>
        <option value="eu">EU</option>
      </select>
      <switch id="updates" name="updates" onchange="updates.changed" value="true" />
      <input id="nickname" name="nickname" value="pilot" onchange="nickname.changed" />
      <textarea id="notes" name="notes" onchange="notes.changed">hello</textarea>
      <button id="submit-profile" type="submit">Submit</button>
      <button id="reset-profile" type="reset">Reset</button>
    </form>
    """

    def __init__(self) -> None:
        super().__init__()
        self.events: list[UIEvent] = []

    def handle_event(self, event: UIEvent) -> None:
        self.events.append(event)


def test_stage1_controls_emit_named_change_events() -> None:
    async def _scenario() -> None:
        app = _StageOneFormApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            accept = app.query_one("#accept", Checkbox)
            app.query_one("#plan", RadioSet)
            region = app.query_one("#region", Select)
            updates = app.query_one("#updates", Switch)
            nickname = app.query_one("#nickname", Input)
            notes = app.query_one("#notes", TextArea)

            accept.value = True
            await pilot.click("#plan-pro")
            region.value = "eu"
            updates.value = False
            nickname.value = "captain"
            notes.text = "updated"
            await pilot.pause()

            by_name = {event.name: event for event in app.events}
            assert by_name["accept.changed"].value == "true"
            assert by_name["plan.changed"].value == "pro"
            assert by_name["region.changed"].value == "eu"
            assert by_name["updates.changed"].value == "false"
            assert by_name["nickname.changed"].value == "captain"
            assert by_name["notes.changed"].value == "updated"

    asyncio.run(_scenario())


def test_stage1_form_submit_validation_and_reset_contracts() -> None:
    async def _scenario() -> None:
        app = _StageOneFormApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            await pilot.click("#submit-profile")
            await pilot.pause()
            invalid = [event for event in app.events if event.name == "profile.invalid"]
            assert len(invalid) == 1
            invalid_payload = json.loads(str(invalid[0].value))
            assert invalid_payload["errors"]["accept"] == "required"

            app.query_one("#accept", Checkbox).value = True
            app.query_one("#nickname", Input).value = "commander"
            app.query_one("#notes", TextArea).text = "note-2"
            app.query_one("#region", Select).value = "eu"
            app.query_one("#updates", Switch).value = False
            app.query_one("#plan-pro", RadioButton).value = True
            await pilot.pause()

            await pilot.click("#submit-profile")
            await pilot.pause()
            submits = [event for event in app.events if event.name == "profile.submit"]
            assert len(submits) == 1
            payload = json.loads(str(submits[0].value))
            assert payload == {
                "accept": True,
                "nickname": "commander",
                "notes": "note-2",
                "plan": "pro",
                "region": "eu",
                "updates": False,
            }

            await pilot.click("#reset-profile")
            await pilot.pause()
            resets = [event for event in app.events if event.name == "profile.reset"]
            assert len(resets) == 1
            assert app.query_one("#accept", Checkbox).value is False
            assert app.query_one("#nickname", Input).value == "pilot"
            assert app.query_one("#notes", TextArea).text == "hello"
            assert app.query_one("#region", Select).value == "us"
            assert app.query_one("#updates", Switch).value is True
            assert app.query_one("#plan", RadioSet).pressed_button is not None
            assert app.query_one("#plan", RadioSet).pressed_button.label.plain == "Basic"

    asyncio.run(_scenario())


def test_stage1_label_focus_includes_selection_controls() -> None:
    class _LabelFocusApp(BraveApp):
        markup = """
        <div>
          <label id="accept-label" for="accept">Accept terms</label>
          <checkbox id="accept" />
        </div>
        """

    async def _scenario() -> None:
        app = _LabelFocusApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#accept-label")
            await pilot.pause()
            assert app.focused is app.query_one("#accept", Checkbox)

    asyncio.run(_scenario())


def test_stage1_disabled_and_readonly_behavior() -> None:
    class _ReadonlyApp(BraveApp):
        markup = """
        <div>
          <switch id="disabled-switch" disabled />
          <textarea id="readonly-text" readonly>example</textarea>
        </div>
        """

    async def _scenario() -> None:
        app = _ReadonlyApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            disabled_switch = app.query_one("#disabled-switch", Switch)
            readonly_text = app.query_one("#readonly-text", TextArea)
            assert disabled_switch.disabled is True
            assert readonly_text.read_only is True

    asyncio.run(_scenario())


def test_stage1_bsml_feedback_attributes_map_to_tooltips() -> None:
    class _TooltipApp(BraveApp):
        markup = """
        <div>
          <input
            id="nickname"
            name="nickname"
            value="pilot"
            tooltip="Unique handle shown in chat"
            warning="Changing this can break references"
            suggestion="Use lowercase letters"
          />
          <select
            id="region"
            name="region"
            help="Pick the nearest data plane"
          >
            <option value="us" selected>US</option>
            <option value="eu">EU</option>
          </select>
        </div>
        """

    async def _scenario() -> None:
        app = _TooltipApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            nickname = app.query_one("#nickname", Input)
            region = app.query_one("#region", Select)
            assert isinstance(nickname.tooltip, str)
            assert "Unique handle shown in chat" in nickname.tooltip
            assert "Warning: Changing this can break references" in nickname.tooltip
            assert "Tip: Use lowercase letters" in nickname.tooltip
            assert isinstance(region.tooltip, str)
            assert "Tip: Pick the nearest data plane" in region.tooltip

    asyncio.run(_scenario())


def test_stage1_bsml_inline_feedback_auto_renders_and_validates() -> None:
    class _FeedbackApp(BraveApp):
        markup = """
        <form id="feedback-form" onsubmit="feedback.submit" oninvalid="feedback.invalid">
          <input
            id="name-input"
            name="name"
            required
            warning="Use your rollout alias"
          />
          <button id="feedback-submit" type="submit">Submit</button>
        </form>
        """

    async def _scenario() -> None:
        app = _FeedbackApp()
        async with app.run_test() as pilot:

            def _feedback_text(widget: Static) -> str:
                rendered = widget.render()
                return rendered.plain if hasattr(rendered, "plain") else str(rendered)

            await pilot.pause()
            name_input = app.query_one("#name-input", Input)
            feedback = name_input.parent.query_one(".bsml-field-feedback", Static)
            assert _feedback_text(feedback) == "Use your rollout alias"
            assert feedback.has_class("bsml-field-feedback-warning")

            name_input.value = "captain"
            await pilot.pause()
            name_input.value = ""
            await pilot.pause()
            assert _feedback_text(feedback) == "required"
            assert feedback.has_class("bsml-field-feedback-error")

            name_input.value = "pilot"
            await pilot.pause()
            assert _feedback_text(feedback) == "Use your rollout alias"
            assert feedback.has_class("bsml-field-feedback-warning")

    asyncio.run(_scenario())


def test_stage1_date_time_and_calendar_picker_contracts() -> None:
    class _PickerFormApp(BraveApp):
        markup = """
        <form id="schedule-form" onsubmit="schedule.submit" oninvalid="schedule.invalid">
          <date-picker
            id="start-date"
            name="start_date"
            onchange="start_date.changed"
            required
            min="2026-01-01"
            max="2026-12-31"
          />
          <time-picker
            id="start-time"
            name="start_time"
            onchange="start_time.changed"
            required
            min="08:00"
            max="20:00"
          />
          <calendar-picker
            id="billing-date"
            name="billing_date"
            month="2026-10"
            value="2026-10-01"
            onchange="billing_date.changed"
            required
          />
          <button id="submit-schedule" type="submit">Submit</button>
        </form>
        """

        def __init__(self) -> None:
            super().__init__()
            self.events: list[UIEvent] = []

        def handle_event(self, event: UIEvent) -> None:
            self.events.append(event)

    async def _scenario() -> None:
        app = _PickerFormApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            app.set_text("start-date", "2026-10-24")
            app.set_text("start-time", "09:30")
            app.query_one("#billing-date", Select).value = "2026-10-11"
            await pilot.pause()

            by_name = {event.name: event for event in app.events}
            assert by_name["start_date.changed"].value == "2026-10-24"
            assert by_name["start_time.changed"].value == "09:30"
            assert by_name["billing_date.changed"].value == "2026-10-11"

            await pilot.click("#submit-schedule")
            await pilot.pause()
            submits = [event for event in app.events if event.name == "schedule.submit"]
            assert submits
            payload = json.loads(str(submits[-1].value))
            assert payload == {
                "billing_date": "2026-10-11",
                "start_date": "2026-10-24",
                "start_time": "09:30",
            }

            app.set_text("start-time", "22:59")
            app._submit_form(app._node_by_id["schedule-form"])  # noqa: SLF001 - validation contract check
            await pilot.pause()
            invalid_events = [event for event in app.events if event.name == "schedule.invalid"]
            assert invalid_events
            invalid_payload = json.loads(str(invalid_events[-1].value))
            assert invalid_payload["errors"]["start_time"] == "must be at or before 20:00"

    asyncio.run(_scenario())


def test_stage1_html_input_length_and_visibility_attributes() -> None:
    class _HtmlInputApp(BraveApp):
        markup = """
        <div>
          <p id="term" class="term" hide>Hidden helper text</p>
          <form id="name-form" onsubmit="name.submit" oninvalid="name.invalid">
            <input
              type="text"
              id="name"
              name="name"
              required
              minlength="4"
              maxlength="8"
              size="10"
            />
            <button id="save" type="submit" value="Save"></button>
          </form>
        </div>
        """

        def __init__(self) -> None:
            super().__init__()
            self.events: list[UIEvent] = []

        def handle_event(self, event: UIEvent) -> None:
            self.events.append(event)

    async def _scenario() -> None:
        app = _HtmlInputApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            term = app.query_one("#term", Static)
            assert term.has_class("term")
            assert term.display is False

            await pilot.click("#save")
            await pilot.pause()
            invalid = [event for event in app.events if event.name == "name.invalid"]
            assert invalid
            payload = json.loads(str(invalid[-1].value))
            assert payload["errors"]["name"] == "required"

            name_input = app.query_one("#name", Input)
            name_input.value = "abc"
            app._submit_form(app._node_by_id["name-form"])  # noqa: SLF001 - validation contract check
            await pilot.pause()
            invalid = [event for event in app.events if event.name == "name.invalid"]
            payload = json.loads(str(invalid[-1].value))
            assert payload["errors"]["name"] == "must be at least 4 characters"

            name_input.value = "abcdefgh9"
            app._submit_form(app._node_by_id["name-form"])  # noqa: SLF001 - validation contract check
            await pilot.pause()
            invalid = [event for event in app.events if event.name == "name.invalid"]
            payload = json.loads(str(invalid[-1].value))
            assert payload["errors"]["name"] == "must be at most 8 characters"

            name_input.value = "captain"
            app._submit_form(app._node_by_id["name-form"])  # noqa: SLF001 - validation contract check
            await pilot.pause()
            submits = [event for event in app.events if event.name == "name.submit"]
            assert submits
            assert json.loads(str(submits[-1].value)) == {"name": "captain"}

    asyncio.run(_scenario())
