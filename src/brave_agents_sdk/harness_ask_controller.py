"""Wire the ``/<harness>`` slash command into the BRAVE TUI."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Mapping
from typing import Any

from brave_agents_sdk.harness_error import HarnessError
from brave_agents_sdk.harness_output_parts import HarnessOutputParts
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_question_bridge import (
    DEFAULT_POPUP_WAIT_SECONDS,
    HarnessQuestionBridge,
    render_form,
)
from brave_agents_sdk.harness_service import HarnessService
from brave_agents_sdk.harness_unavailable_error import HarnessUnavailableError

logger = logging.getLogger(__name__)

ASK_TIMEOUT_SECONDS = 300.0
USER_LINE_STYLE = "bold cyan"
USER_LINE_ACCENT = "cyan"
ANSWER_LINE_STYLE = "bold green"
ANSWER_LINE_ACCENT = "green"
SELECTION_STATUS_SLOT = "left"
SELECTION_STATUS_PRIORITY = 0


class HarnessAskController:
    """Register ``/<harness>`` once. Questions from the harness open a TUI popup.

    Attributes:
        command: The slash command, for example ``/copilot``.
    """

    def __init__(
        self,
        service: HarnessService,
        harness_name: str,
        popup_wait_seconds: float = DEFAULT_POPUP_WAIT_SECONDS,
    ) -> None:
        """Bind the controller to one harness service.

        Args:
            service: The service that runs one prompt through the harness.
            harness_name: Harness identifier, used in the command and panel titles.
            popup_wait_seconds: Seconds that each question or permission popup waits.
        """
        self._service = service
        self._harness_name = harness_name
        self._popup_wait_seconds = popup_wait_seconds
        self.command = f"/{harness_name}"
        self.model_command = "/harness:model"
        self.activate_command = f"{self.command}:activate"
        self.deactivate_command = f"{self.command}:deactivate"
        self._services: Mapping[str, Any] = {}
        self._status: Any = None
        self._registered = False

    def register(self, services: Mapping[str, object]) -> bool:
        """Register the slash command when the host has a TUI.

        Args:
            services: The services that the host passes to the extension. Kept
                by reference, so the TUI renderer is read at each call.

        Returns:
            True when the command is registered. False when the host has no TUI.
        """
        if self._registered:
            return True
        sdk = services.get("tui.sdk") if "tui.sdk" in services else None
        runtime = getattr(sdk, "runtime", None)
        commands = getattr(sdk, "commands", None)
        status = getattr(sdk, "status", None)
        if runtime is None or commands is None or status is None:
            logger.debug(
                "%s: no TUI runtime in services (tui.sdk); %s is not registered",
                self._harness_name,
                self.command,
            )
            return False
        self._services = services
        commands.register(
            self.command,
            description=f"Ask {self._harness_name} one prompt, or pick its model",
            handler=lambda app, args: self._dispatch(app, runtime, args),
            man_page=_man_page(self.command, self._harness_name),
        )
        commands.register(
            self.model_command,
            description=f"Pick the {self._harness_name} model, then its reasoning effort",
            handler=lambda app, args: self._open_model_picker(app, runtime),
            man_page=_model_man_page(self.model_command, self._harness_name),
        )
        commands.register(
            self.activate_command,
            description=f"Prefix every command-center input with {self.command} until deactivated",
            handler=lambda app, args: self._set_prefix(runtime, f"{self.command} "),
            man_page=_activate_man_page(self.activate_command, self.command, self.deactivate_command),
        )
        commands.register(
            self.deactivate_command,
            description=f"Stop the {self.command} prefix on command-center input",
            handler=lambda app, args: self._set_prefix(runtime, None),
            man_page=_activate_man_page(self.activate_command, self.command, self.deactivate_command),
        )
        self._status = status
        self._registered = True
        self._update_selection_status(lambda fn, *args: fn(*args))
        return True

    def _set_prefix(self, runtime: Any, prefix: str | None) -> str:
        runtime.set_command_center_prefix(prefix)
        if prefix is None:
            return f"{self._harness_name}: prefix off. Command-center input runs as typed."
        return (
            f"{self._harness_name}: prefix on. Type a prompt and press enter. "
            f"To run another command, delete the {self.command} prefix first."
        )

    def _dispatch(self, app: Any, runtime: Any, args: object) -> str:
        tokens = _tokens(args)
        if not tokens:
            return f"{self._harness_name}: no prompt given. fix: run {self.command} <prompt>."
        if not callable(getattr(app, "call_from_thread", None)):
            return (
                f"{self._harness_name}: the TUI cannot run background work. "
                f"fix: start the BRAVE TUI, then run {self.command}."
            )
        worker = threading.Thread(target=self._run, args=(" ".join(tokens), app, runtime), daemon=True)
        worker.start()
        return f"{self._harness_name}: running. Thinking, tools, and the answer show in the bottom panel."

    def _open_model_picker(self, app: Any, runtime: Any) -> str:
        return self._start_picker(app, self.model_command, self._pick_model, runtime)

    def _start_picker(self, app: Any, command: str, target: Any, runtime: Any) -> str:
        if not callable(getattr(app, "call_from_thread", None)):
            return (
                f"{self._harness_name}: the TUI cannot run background work. "
                f"fix: start the BRAVE TUI, then run {command}."
            )
        worker = threading.Thread(target=target, args=(app, runtime), daemon=True)
        worker.start()
        return f"{self._harness_name}: choose an option in the popup."

    def _pick_model(self, app: Any, runtime: Any) -> None:
        panel = f"{self._harness_name}: model"
        try:
            cards = self._service.list_models()
            if not cards:
                app.call_from_thread(
                    runtime.append_bottom_panel, panel, f"{self._harness_name} offers no model list."
                )
                return
            labels = {_card_label(card): str(card["id"]) for card in cards}
            label_by_id = {model_id: label for label, model_id in labels.items()}
            current = self._service.current_selection()
            efforts = tuple(self._service.list_efforts())
            fields: list[dict[str, object]] = [
                {
                    "name": "model",
                    "kind": "dropdown",
                    "label": "Model",
                    "options": list(labels),
                    "value": label_by_id.get(current["model"], next(iter(labels))),
                }
            ]
            if efforts:
                fields.append(
                    {
                        "name": "effort",
                        "kind": "dropdown",
                        "label": "Reasoning effort (levels of the current model)",
                        "options": list(efforts),
                        "value": current["effort"] if current["effort"] in efforts else efforts[0],
                    }
                )
            values = render_form(
                self._services,
                self._harness_name,
                f"{self._harness_name}: model and reasoning effort",
                f"Choose the {self._harness_name} model and reasoning effort for the next prompts.",
                fields,
            )
            if values is None:
                app.call_from_thread(runtime.append_bottom_panel, panel, "Model unchanged.")
                return
            chosen = labels[str(values["model"])]
            self._service.set_model(chosen)
            message = f"Model set to {chosen}."
            if efforts:
                effort = str(values["effort"])
                self._service.set_effort(effort)
                message += f" Reasoning effort set to {effort}."
            else:
                message += f" {self._harness_name} offers no reasoning effort."
        except (HarnessError, RuntimeError) as exc:
            app.call_from_thread(runtime.append_bottom_panel, panel, str(exc))
            return
        self._publish_selection(app, runtime)
        app.call_from_thread(runtime.append_bottom_panel, panel, message)

    def _publish_selection(self, app: Any, runtime: Any) -> None:
        self._update_selection_status(lambda fn, *args: app.call_from_thread(fn, *args))

    def _update_selection_status(self, invoke: Callable[..., None]) -> None:
        """Show the model and reasoning effort in the footer left slot. Clear it when there is no model."""
        try:
            selection = self._service.current_selection()
        except HarnessError as exc:
            logger.warning("%s: cannot read the model selection for the footer: %s", self._harness_name, exc)
            return
        model = selection.get("model", "")
        if not model:
            invoke(self._status.clear, self._harness_name, SELECTION_STATUS_SLOT)
            return
        effort = selection.get("effort", "")
        text = f"{self._harness_name}: {model}"
        if effort:
            text += f", effort {effort}"
        invoke(
            self._status.set,
            self._harness_name,
            SELECTION_STATUS_SLOT,
            text,
            SELECTION_STATUS_PRIORITY,
        )

    def _run(self, prompt: str, app: Any, runtime: Any) -> None:
        bridge = HarnessQuestionBridge(self._services, self._harness_name, self._popup_wait_seconds)
        parts = HarnessOutputParts()

        def publish(footer: str) -> None:
            app.call_from_thread(
                runtime.replace_last_bottom_panel,
                prompt,
                parts.body(),
                footer,
                accent=ANSWER_LINE_ACCENT,
                header_style=ANSWER_LINE_STYLE,
                thinking=parts.thinking(),
                tools=parts.tools(),
            )

        def on_event(event: Mapping[str, str]) -> None:
            kind = event.get("kind")
            text = event.get("text", "")
            if kind == HarnessEventKind.TEXT_DELTA.value:
                parts.add_answer(text)
            elif kind == HarnessEventKind.THINKING.value:
                parts.add_thinking(text)
            elif kind == HarnessEventKind.TOOL.value:
                parts.add_tool(f"[tool] {text}\n")
            else:
                return
            publish("running")

        app.call_from_thread(
            runtime.append_bottom_panel,
            prompt,
            "",
            "running",
            accent=USER_LINE_ACCENT,
            header_style=USER_LINE_STYLE,
        )
        try:
            outcome = self._service.invoke(
                prompt=prompt,
                timeout_seconds=ASK_TIMEOUT_SECONDS,
                on_event=on_event,
                on_question=bridge.ask,
            )
        except HarnessUnavailableError as exc:
            publish(f"failed: {exc}")
            return
        except Exception:
            logger.exception("%s: %s run failed unexpectedly", self._harness_name, self.command)
            publish("failed: the run failed unexpectedly. fix: read the log for the traceback.")
            return
        if outcome["status"] == "completed":
            if not parts.has_answer():
                parts.add_answer(outcome["text"])
            publish("completed")
            self._publish_selection(app, runtime)
            return
        detail = outcome["error_message"] or outcome["status"]
        publish(f"{outcome['status']}: {detail}")
        self._publish_selection(app, runtime)


def _card_label(card: Mapping[str, str]) -> str:
    parts = (card.get("name", ""), card.get("description", ""), card.get("usage", ""))
    return " · ".join(part for part in parts if part)


def _man_page(command: str, harness_name: str) -> str:
    return (
        f"# {command}\n\n"
        f"Sends one prompt to the {harness_name} harness. Type the prompt after the command, "
        f"for example `{command} Summarise the README`.\n\n"
        "The command returns at once. Each run adds one box to the bottom panel. "
        "Your prompt shows in bold white. Thinking folds under it, and ctrl+o expands it in dim text. "
        "Tool calls show in yellow, and the answer in plain text. "
        "The box updates while the run goes. "
        "When the harness asks a question or asks permission to run a tool, a popup opens. "
        "Answer it to continue the run."
    )


def _model_man_page(command: str, harness_name: str) -> str:
    return (
        f"# {command}\n\n"
        f"Opens a popup that lists the {harness_name} models. Each entry shows the name, "
        "the description, and the usage. Choose one. "
        "Then a popup lists the reasoning effort levels for that model. Choose one. "
        "Some models reject some levels. Then the popup shows the reason from the harness.\n\n"
        "The choices apply to the next prompts in this TUI session. "
        "The last choices are saved and used by the next TUI session.\n"
    )


def _activate_man_page(activate: str, command: str, deactivate: str) -> str:
    return (
        f"# {activate}\n\n"
        f"Puts `{command} ` in the command-center input after each run. "
        "Type a prompt after the prefix and press enter. "
        "To run another command, delete the prefix in the input.\n\n"
        f"Run `{deactivate}` to stop the prefix.\n"
    )


def _tokens(args: object) -> list[str]:
    if isinstance(args, (list, tuple)):
        return [str(item) for item in args if str(item).strip()]
    return str(args or "").split()
