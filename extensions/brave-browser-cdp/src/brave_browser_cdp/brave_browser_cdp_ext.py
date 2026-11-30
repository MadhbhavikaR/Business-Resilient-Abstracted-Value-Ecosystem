"""Entry point for the brave-browser-cdp extension."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from brave_core_sdk import CliCommand, ExtensionContract

from brave_browser_cdp.brave_browser_cdp_cli_commands import BraveBrowserCdpCliCommands
from brave_browser_cdp_services.brave_browser_cdp_analyze_service import BraveBrowserCdpAnalyzeService
from brave_browser_cdp_services.brave_browser_cdp_bindings import BraveBrowserCdpBindings
from brave_browser_cdp_services.brave_browser_cdp_capture_service import BraveBrowserCdpCaptureService
from brave_browser_cdp_services.brave_browser_cdp_flow_builder import FlowBuilder
from brave_browser_cdp_services.brave_browser_cdp_mermaid_renderer import MermaidRenderer
from brave_browser_cdp_services.brave_browser_cdp_screen_writer import ScreenWriter
from brave_browser_cdp_services.brave_browser_cdp_settings import BraveBrowserCdpSettings
from brave_browser_cdp_services.brave_browser_cdp_spec_loader import SpecLoader

CAPABILITY_ANALYZE = "webui.analyze"


class BraveBrowserCdpExtension(ExtensionContract):
    """Record a web UI in a Chromium browser over CDP and turn it into screen specs."""

    def __init__(self) -> None:
        """Wire the services once. Bindings fill in during ``provide_services``."""
        super().__init__(
            name="brave-browser-cdp",
            version="1.0.0",
            capabilities=(CAPABILITY_ANALYZE,),
        )
        self._config: dict[str, Any] = {}
        self._bindings = BraveBrowserCdpBindings()
        self._capture_service = BraveBrowserCdpCaptureService()
        self._analyze_service = BraveBrowserCdpAnalyzeService(
            loader=SpecLoader(self._bindings),
            builder=FlowBuilder(),
            writer=ScreenWriter(MermaidRenderer()),
        )

    def on_initialize(self, config: object | None = None) -> None:
        """Keep the ``extensions.brave-browser-cdp`` settings mapping."""
        self._config = dict(config or {})

    def provide_services(self, context: object) -> dict[str, object]:
        """Bind the optional ``auth`` and ``http.client`` services."""
        self._bindings.bind(getattr(context, "services", None) if context is not None else None)
        return {CAPABILITY_ANALYZE: self._capability_analyze}

    def run(self, context: object) -> list[object]:
        """No runtime outputs are emitted by this extension."""
        del context
        return []

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        """Expose ``webui:capture`` and ``webui:analyze``."""
        return BraveBrowserCdpCliCommands(config, self._capture_service, self._analyze_service).commands()

    def _capability_analyze(self, payload: dict[str, object]) -> dict[str, object]:
        capture = _payload_text(payload, "capture")
        output = _payload_text(payload, "output")
        swagger = _payload_text(payload, "swagger", required=False) or None
        settings = BraveBrowserCdpSettings.from_mapping(self._config)
        return self._analyze_service.analyze(
            settings, Path(capture).expanduser(), Path(output).expanduser(), swagger
        )


def _payload_text(payload: Mapping[str, object], key: str, required: bool = True) -> str:
    value = payload.get(key)
    if value is None or value == "":
        if required:
            raise ValueError(f"{key} is required in the webui.analyze payload. fix: pass {key}")
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{key} must be text in the webui.analyze payload. fix: pass {key} as a string")
    return value.strip()
