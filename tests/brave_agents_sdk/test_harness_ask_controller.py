from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from brave.engine.services import ServiceRegistry
from brave_agents_sdk.harness_ask_controller import HarnessAskController
from brave_tui_sdk.sdk_namespace_factory import build_tui_sdk_namespaces


class _Commands:
    def __init__(self) -> None:
        self.handlers: dict[str, Any] = {}

    def register(self, name: str, *, description: str, handler: Any, man_page: str) -> None:
        self.handlers[name] = handler


class _Service:
    def __init__(self) -> None:
        self.set_model_calls: list[str] = []

    def list_models(self) -> list[dict[str, str]]:
        return [{"id": "m1", "name": "Model 1", "description": "", "usage": "1x"}]

    def set_model(self, model: str) -> None:
        self.set_model_calls.append(model)

    def current_selection(self) -> dict[str, str]:
        return {"model": "", "effort": ""}


class _Runtime:
    def __init__(self) -> None:
        self.prefixes: list[str | None] = []

    def set_command_center_prefix(self, prefix: str | None) -> None:
        self.prefixes.append(prefix)


class _Status:
    """Fake of the SDK status namespace (sdk.status.set / sdk.status.clear)."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str | None, int | None]] = []

    def set(
        self, extension_id: str, slot: str, text: str, priority: int = 0, context: str = "global"
    ) -> None:
        self.calls.append((extension_id, slot, text, priority))

    def clear(self, extension_id: str, slot: str | None = None) -> None:
        self.calls.append((extension_id, slot or "", None, None))


def _controller() -> tuple[HarnessAskController, _Commands, _Service, _Runtime]:
    service = _Service()
    controller = HarnessAskController(service, "copilot")  # type: ignore[arg-type]
    commands = _Commands()
    runtime = _Runtime()
    sdk = SimpleNamespace(runtime=runtime, commands=commands, status=_Status())
    assert controller.register({"tui.sdk": sdk}) is True
    return controller, commands, service, runtime


def test_register_returns_false_without_tui_service() -> None:
    controller = HarnessAskController(_Service(), "copilot")  # type: ignore[arg-type]

    assert controller.register({}) is False


def test_register_accepts_the_real_service_registry() -> None:
    registry = ServiceRegistry("host")
    registry.add("tui.sdk", SimpleNamespace(runtime=_Runtime(), commands=_Commands(), status=_Status()))
    controller = HarnessAskController(_Service(), "copilot")  # type: ignore[arg-type]

    assert controller.register(registry) is True

    empty = HarnessAskController(_Service(), "copilot")  # type: ignore[arg-type]
    assert empty.register(ServiceRegistry("host")) is False


def test_registers_prompt_model_and_prefix_commands() -> None:
    _, commands, _, _ = _controller()

    assert set(commands.handlers) == {
        "/copilot",
        "/harness:model",
        "/copilot:activate",
        "/copilot:deactivate",
    }


def test_register_shows_the_stored_selection_in_the_footer_without_a_prompt() -> None:
    class _SelectionService(_Service):
        def current_selection(self) -> dict[str, str]:
            return {"model": "m1", "effort": "low"}

    status = _Status()
    controller = HarnessAskController(_SelectionService(), "copilot")  # type: ignore[arg-type]

    sdk = SimpleNamespace(runtime=_Runtime(), commands=_Commands(), status=status)
    assert controller.register({"tui.sdk": sdk}) is True

    assert status.calls == [("copilot", "left", "copilot: m1, effort low", 0)]


def test_footer_status_registers_through_the_real_tui_sdk_namespaces() -> None:
    class _SelectionService(_Service):
        def current_selection(self) -> dict[str, str]:
            return {"model": "m1", "effort": "low"}

    class _HostCommands:
        def __init__(self) -> None:
            self.handlers: dict[str, Any] = {}

        def register(
            self,
            command: str,
            *,
            description: str,
            handler: Any,
            allow_when_locked: bool = False,
            man_page: str = "",
        ) -> None:
            self.handlers[command] = handler

    class _HostRuntime:
        def __init__(self) -> None:
            self.commands = _HostCommands()
            self.status: list[tuple[str, str, str]] = []

        def set_status_contribution(
            self, extension_id: str, slot: str, text: str, priority: int = 0, context: str = "global"
        ) -> None:
            self.status.append((extension_id, slot, text))

        def clear_status_contribution(self, extension_id: str, slot: str | None = None) -> None:
            self.status.append((extension_id, slot or "", ""))

    host = _HostRuntime()
    controller = HarnessAskController(_SelectionService(), "copilot")  # type: ignore[arg-type]
    sdk = SimpleNamespace(**build_tui_sdk_namespaces(host, owner="copilot"))

    assert controller.register({"tui.sdk": sdk}) is True

    assert host.status == [("copilot", "left", "copilot: m1, effort low")]

    _, commands, _, runtime = _controller()

    commands.handlers["/copilot:activate"](SimpleNamespace(), [])
    commands.handlers["/copilot:deactivate"](SimpleNamespace(), [])

    assert runtime.prefixes == ["/copilot ", None]


def test_prompt_starting_with_model_is_not_the_picker() -> None:
    _, commands, service, _ = _controller()

    # An app without call_from_thread makes the prompt handler return at once
    # with the prompt-command message. The picker is never opened.
    reply = commands.handlers["/copilot"](SimpleNamespace(), ["model", "list", "files"])

    assert "fix: start the BRAVE TUI, then run /copilot." in reply
    assert service.set_model_calls == []


class _PickerService(_Service):
    def __init__(self) -> None:
        super().__init__()
        self.set_effort_calls: list[str] = []

    def list_models(self) -> list[dict[str, str]]:
        return [
            {"id": "m1", "name": "Model 1", "description": "", "usage": "1x"},
            {"id": "m2", "name": "Model 2", "description": "", "usage": "3x"},
        ]

    def current_selection(self) -> dict[str, str]:
        return {"model": "m1", "effort": "low"}

    def list_efforts(self) -> list[str]:
        return ["low", "high"]

    def set_effort(self, effort: str) -> None:
        self.set_effort_calls.append(effort)


class _PickerRenderer:
    def __init__(self, values: dict[str, object] | None) -> None:
        self.values = values
        self.calls: list[dict[str, Any]] = []

    def render_form(
        self,
        title: str,
        message: str,
        fields: list[dict[str, object]],
        timeout_seconds: float | None = None,
    ) -> dict | None:
        self.calls.append({"title": title, "fields": fields, "timeout_seconds": timeout_seconds})
        return self.values


class _PickerApp:
    def call_from_thread(self, callback: Any, *args: object) -> None:
        callback(*args)


class _PickerPanels:
    def __init__(self) -> None:
        self.panels: list[tuple[str, str]] = []

    def append_bottom_panel(self, title: str, text: str) -> None:
        self.panels.append((title, text))


def _picker(
    values: dict[str, object] | None,
) -> tuple[HarnessAskController, _PickerService, _PickerRenderer, _Status]:
    service = _PickerService()
    renderer = _PickerRenderer(values)
    status = _Status()
    controller = HarnessAskController(service, "copilot")  # type: ignore[arg-type]
    controller.register(
        {
            "tui.sdk": SimpleNamespace(runtime=_Runtime(), commands=_Commands(), status=status),
            "interaction.renderer.tui": renderer,
        }
    )
    return controller, service, renderer, status


def test_model_and_effort_are_chosen_in_one_popup() -> None:
    controller, service, renderer, status = _picker({"model": "Model 2 · 3x", "effort": "high"})
    panels = _PickerPanels()

    controller._pick_model(_PickerApp(), panels)

    assert len(renderer.calls) == 1
    fields = renderer.calls[0]["fields"]
    assert [field["name"] for field in fields] == ["model", "effort"]
    assert fields[0]["value"] == "Model 1 · 1x"
    assert fields[1]["value"] == "low"
    assert service.set_model_calls == ["m2"]
    assert service.set_effort_calls == ["high"]
    assert "Reasoning effort set to high." in panels.panels[-1][1]
    assert status.calls[-1] == ("copilot", "left", "copilot: m1, effort low", 0)


def test_cancelled_model_popup_changes_nothing() -> None:
    controller, service, _, _ = _picker(None)
    panels = _PickerPanels()

    controller._pick_model(_PickerApp(), panels)

    assert service.set_model_calls == []
    assert service.set_effort_calls == []
    assert panels.panels == [("copilot: model", "Model unchanged.")]
