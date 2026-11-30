"""Analyse a capture, with or without a spec, and write the flow outputs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from brave_browser_cdp_services.brave_browser_cdp_capture_store import CaptureStore
from brave_browser_cdp_services.brave_browser_cdp_flow_builder import FlowBuilder
from brave_browser_cdp_services.brave_browser_cdp_openapi_index import OpenApiIndex
from brave_browser_cdp_services.brave_browser_cdp_screen_writer import ScreenWriter
from brave_browser_cdp_services.brave_browser_cdp_settings import BraveBrowserCdpSettings
from brave_browser_cdp_services.brave_browser_cdp_spec_loader import SpecLoader


class BraveBrowserCdpAnalyzeService:
    """Build the flow from a capture. A spec is optional."""

    def __init__(self, loader: SpecLoader, builder: FlowBuilder, writer: ScreenWriter) -> None:
        """Store the spec loader, flow builder, and screen writer."""
        self._loader = loader
        self._builder = builder
        self._writer = writer

    def analyze(
        self,
        settings: BraveBrowserCdpSettings,
        capture_dir: Path,
        output_dir: Path,
        swagger: str | None,
    ) -> dict[str, Any]:
        """Write the analysis and return a summary.

        Raises:
            ValueError: The capture or spec is invalid.
            RuntimeError: The spec fetch or a file write fails.
        """
        capture = CaptureStore.read(capture_dir)
        operations = ()
        if swagger:
            document = self._loader.load(swagger, settings)
            operations = OpenApiIndex(document).operations()
        model = self._builder.build(capture, operations)
        written = self._writer.write(model, output_dir)
        return {
            "output_dir": str(output_dir),
            "pages": len(model["pages"]),
            "transitions": len(model["transitions"]),
            "matched_calls": len(model["matched_calls"]),
            "unmatched_calls": len(model["unmatched_calls"]),
            "spec_used": bool(swagger),
            "files": [str(path) for path in written],
        }
