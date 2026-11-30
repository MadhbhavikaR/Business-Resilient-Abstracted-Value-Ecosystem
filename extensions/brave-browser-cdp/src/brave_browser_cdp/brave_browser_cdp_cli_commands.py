"""Headless CLI commands for the brave-browser-cdp extension."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_browser_cdp_services.brave_browser_cdp_analyze_service import BraveBrowserCdpAnalyzeService
from brave_browser_cdp_services.brave_browser_cdp_capture_service import BraveBrowserCdpCaptureService
from brave_browser_cdp_services.brave_browser_cdp_settings import BraveBrowserCdpSettings


class BraveBrowserCdpCliCommands:
    """Build the ``webui:capture`` and ``webui:analyze`` command contracts."""

    def __init__(
        self,
        config: Mapping[str, Any],
        capture_service: BraveBrowserCdpCaptureService,
        analyze_service: BraveBrowserCdpAnalyzeService,
    ) -> None:
        """Store the extension config and the services that run each command."""
        self._config = config
        self._capture_service = capture_service
        self._analyze_service = analyze_service

    def commands(self) -> tuple[CliCommand, ...]:
        """Return all brave-browser-cdp CLI commands."""
        return (
            CliCommand(
                name="webui:capture",
                summary="Record a web page flow in a browser over CDP",
                parameters=(
                    CliParameter(name="url", description="Start page URL", required=True),
                    CliParameter(
                        name="output", description="Folder for capture.json and screenshots", required=True
                    ),
                    CliParameter(name="flow", description="Optional flow script file (YAML or JSON)"),
                ),
                handler=self._capture,
            ),
            CliCommand(
                name="webui:analyze",
                summary="Build screen specs and a flow diagram from a capture",
                parameters=(
                    CliParameter(
                        name="capture", description="Capture folder that holds capture.json", required=True
                    ),
                    CliParameter(name="output", description="Folder for analysis files", required=True),
                    CliParameter(
                        name="swagger", description="Optional OpenAPI or Swagger file path or https URL"
                    ),
                ),
                handler=self._analyze,
            ),
        )

    def _capture(self, args: dict[str, str]) -> CliResult:
        try:
            settings = BraveBrowserCdpSettings.from_mapping(self._config)
            result = self._capture_service.capture(
                settings,
                _required(args, "url"),
                Path(_required(args, "output")).expanduser(),
                args.get("flow", "") or "",
            )
        except ValueError as error:
            return CliResult(text=str(error), exit_code=2)
        except RuntimeError as error:
            return CliResult(text=str(error), exit_code=1)
        return CliResult(
            text=(
                f"captured {result['pages']} page(s), {result['transitions']} transition(s), "
                f"{result['api_calls']} API call(s) into {result['capture']}"
            ),
            data=result,
        )

    def _analyze(self, args: dict[str, str]) -> CliResult:
        try:
            settings = BraveBrowserCdpSettings.from_mapping(self._config)
            result = self._analyze_service.analyze(
                settings,
                Path(_required(args, "capture")).expanduser(),
                Path(_required(args, "output")).expanduser(),
                args.get("swagger") or None,
            )
        except ValueError as error:
            return CliResult(text=str(error), exit_code=2)
        except RuntimeError as error:
            return CliResult(text=str(error), exit_code=1)
        return CliResult(
            text=(
                f"analysed {result['pages']} page(s): {result['matched_calls']} matched, "
                f"{result['unmatched_calls']} unmatched API call(s) in {result['output_dir']}"
            ),
            data=result,
        )


def _required(args: Mapping[str, str], key: str) -> str:
    value = args.get(key, "").strip()
    if not value:
        raise ValueError(f"{key} is required. fix: pass --{key}")
    return value
