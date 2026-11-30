"""Inter-extension communication demo extension."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import json
from pathlib import Path

from pydantic import ValidationError

from brave_core_sdk import CliCommand, CliResult, ExtensionContract, Output
from brave_tui_sdk.screen_templates import BsmlTemplateEngine
from brave_examples.usecases.usecase_accordion_builder import UseCaseAccordionBuilder
from inter_extension_communication_demo.inter_demo_screen.inter_demo_controller import (
    InterDemoViewController,
)
from inter_extension_communication_demo.inter_demo_screen.inter_demo_usecase_catalog import (
    InterDemoUseCaseCatalog,
)
from inter_extension_communication_demo.inter_extension_communication_demo_file_record import (
    FileRecord,
)
from inter_extension_communication_demo.inter_extension_communication_demo_reader_report import (
    ReaderReport,
)
from inter_extension_communication_demo import (
    inter_extension_communication_demo_shared_file_locator_service as locator_module,
)
from inter_extension_communication_demo.inter_extension_communication_demo_shared_file_store import (
    SharedFileStore,
)
from inter_extension_communication_demo.inter_extension_communication_demo_writer_record import (
    WriterRecord,
)
from inter_extension_communication_demo.inter_extension_communication_demo_writer_settings import (
    WriterSettings,
)
from inter_extension_communication_demo.services.inter_demo_sdk_service import (
    InterDemoSdkService,
)


class InterExtensionCommunicationDemoExtension(ExtensionContract):
    """Writes the shared file and exposes metadata to other extensions."""

    def __init__(self) -> None:
        super().__init__(
            name="inter-extension-communication-demo",
            version="1.0.0",
            capabilities=("inter.demo.write", "inter.demo.path", "inter.demo.read"),
            output_types=("inter.demo.writer.record",),
        )
        self._settings = WriterSettings()
        self._sdk = None
        self._commands_registered = False
        self._capability_registered = False
        self._locator = locator_module.SharedFileLocatorService()
        self._last_record: FileRecord | None = None
        self._view_controller = InterDemoViewController()
        self._templates = BsmlTemplateEngine(self._view_controller.root_path())
        self._extension_root: Path | None = None

    def on_initialize(self, config: object | None = None) -> None:
        payload = dict(config or {})
        try:
            self._settings = WriterSettings.model_validate(payload)
        except ValidationError as error:
            raise ValueError(f"invalid inter-extension-communication-demo config: {error}") from error

    def run(self, context: object) -> list[Output]:
        self._extension_root = getattr(context, "root", None)
        self._sdk = InterDemoSdkService(getattr(context, "services", None)).get("tui.sdk")
        record = SharedFileStore(Path.home(), self._settings).write()
        self._locator.update(record)
        self._last_record = record
        if self._sdk is not None:
            self._register_capability()
            self._register_commands()
            self._update_tui_status(record)
            return []
        return [self._output_for_record(record)]

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        return (
            CliCommand(
                name="inter-extension-communication-demo:write",
                summary="Write the shared JSON file and publish its record to other extensions",
                handler=self._cli_write,
            ),
        )

    def _cli_write(self, _args: dict[str, str]) -> CliResult:
        record = SharedFileStore(Path.home(), self._settings).write()
        self._locator.update(record)
        self._last_record = record
        text = f"wrote {record.path}\nsha256 {record.sha256}"
        return CliResult(text=text, data={"path": str(record.path), "sha256": record.sha256})

    def provide_services(self, context: object) -> dict[str, object]:
        del context
        return {"inter.demo.share": self._locator}

    def _register_commands(self) -> None:
        if self._commands_registered or self._sdk is None:
            return
        self._sdk.commands.register(
            "/inter-extension-demo:write",
            description="Generate or refresh the shared demo file",
            handler=lambda app, args: self._handle_write(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("writer.md"),
        )
        self._sdk.commands.register(
            "/inter-extension-demo:path",
            description="Show shared file metadata for inter-extension communication",
            handler=lambda app, args: self._handle_path(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("writer.md"),
        )
        self._sdk.commands.register(
            "/inter-extension-demo:read",
            description="Read shared file and show preview for direct extension collaboration",
            handler=lambda app, args: self._handle_read(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("writer.md"),
        )
        self._sdk.commands.register(
            "/inter-extension-demo:screen",
            description="Render extension workspace screen from per-component BSML files",
            handler=lambda app, args: self._handle_screen(app, args),
            allow_when_locked=True,
            man_page=self._load_help_page("writer.md"),
        )
        self._commands_registered = True

    def _register_capability(self) -> None:
        if self._capability_registered or self._sdk is None:
            return
        self._sdk.capabilities.register(self.name, "inter.demo.path", self._handle_path_capability)
        self._sdk.capabilities.register(self.name, "inter.demo.read", self._handle_read_capability)
        self._capability_registered = True

    def _update_tui_status(self, record: FileRecord) -> None:
        if self._sdk is None:
            return
        self._sdk.status.set(self.name, "left", f"shared file ready: {record.path.name}", priority=5)
        self._sdk.status.set_icon(
            self.name,
            icon_id="shared-file",
            icon="📦",
            value=record.path.name,
            tooltip=f"Shared demo file: {record.path}",
            active=True,
            priority=4,
        )

    def _handle_write(self, app: object, _args: list[str]) -> str:
        record = SharedFileStore(Path.home(), self._settings).write()
        self._locator.update(record)
        self._last_record = record
        self._update_tui_status(record)
        if self._sdk is not None:
            self._sdk.notifications.push(
                severity="success",
                source=self.name,
                text=f"Shared file updated at {record.path}",
                action_command="/inter-extension-demo:path",
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer(f"Wrote {record.path.name}")
        return f"wrote shared file: {record.path}"

    def _handle_path(self, app: object, _args: list[str]) -> str:
        record = self._require_record()
        if self._sdk is not None:
            self._sdk.runtime.show_workspace_layout_page(
                title=self._screen_template_text("components/title-path.bsml", {}),
                layout=self._layout_from_bsml_components(record),
                next_command="/inter-extension-demo:read",
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Displayed shared file metadata")
        return f"shared file path: {record.path}"

    def _handle_screen(self, app: object, _args: list[str]) -> str:
        if self._sdk is not None:
            self._sdk.runtime.show_workspace_layout_page(
                title=self._screen_template_text("components/title-screen.bsml", {}),
                layout=UseCaseAccordionBuilder().layout(InterDemoUseCaseCatalog().usecases()),
                previous_command="/inter-extension-demo:path",
                next_command="/inter-extension-demo:read",
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Rendered inter-extension use case showcase")
        return "rendered inter-extension demo screen"

    def _handle_read(self, app: object, _args: list[str]) -> str:
        report = self._build_read_report()
        if self._sdk is not None:
            self._sdk.runtime.show_workspace_markdown_page(
                title=self._screen_template_text("components/title-read.bsml", {}),
                markdown=self._read_markdown(report),
                next_command="/workflow-dsl-demo:start",
                previous_command="/inter-extension-demo:path",
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Displayed shared file preview")
        return f"read shared file: {report.path}"

    def _handle_path_capability(self, payload: dict[str, object]) -> dict[str, object]:
        del payload
        record = self._require_record()
        metadata = WriterRecord(
            path=str(record.path),
            bytes=record.path.stat().st_size,
            sha256=record.sha256,
            message=str(record.content.get("message", "")),
            generated_at=str(record.content.get("generated_at", "")),
        )
        return metadata.model_dump()

    def _handle_read_capability(self, payload: dict[str, object]) -> dict[str, object]:
        del payload
        return self._build_read_report().model_dump()

    def _require_record(self) -> FileRecord:
        if self._last_record is None:
            raise RuntimeError("shared file not generated yet")
        return self._last_record

    def _output_for_record(self, record: FileRecord) -> Output:
        payload = WriterRecord(
            path=str(record.path),
            bytes=record.path.stat().st_size,
            sha256=record.sha256,
            message=str(record.content.get("message", "")),
            generated_at=str(record.content.get("generated_at", "")),
        ).model_dump()
        return Output(
            type_name="inter.demo.writer.record",
            producer=self.name,
            payload=payload,
        )

    def _build_read_report(self) -> ReaderReport:
        record = self._require_record()
        text = record.path.read_text(encoding="utf-8")
        preview = "\n".join(text.splitlines()[:8])
        return ReaderReport(
            path=str(record.path),
            bytes=record.path.stat().st_size,
            sha256=record.sha256,
            message=str(record.content.get("message", "")),
            generated_at=str(record.content.get("generated_at", "")),
            preview=preview,
        )

    def _metadata_markdown(self, record: FileRecord) -> str:
        metadata = WriterRecord(
            path=str(record.path),
            bytes=record.path.stat().st_size,
            sha256=record.sha256,
            message=str(record.content.get("message", "")),
            generated_at=str(record.content.get("generated_at", "")),
        )
        return self._screen_template_text(
            relative_file="components/metadata-template.bsml",
            values={
                "path": metadata.path,
                "bytes": str(metadata.bytes),
                "sha256": metadata.sha256,
                "message": metadata.message,
                "generated_at": metadata.generated_at,
            },
        )

    def _read_markdown(self, report: ReaderReport) -> str:
        payload = json.dumps(report.model_dump(exclude={"preview"}), indent=2, sort_keys=True)
        return self._screen_template_text(
            relative_file="components/read-template.bsml",
            values={"payload": payload, "preview": report.preview},
        )

    def _layout_from_bsml_components(self, record: FileRecord) -> dict[str, object]:
        title_component = self._templates.render_component("components/title.bsml")
        summary_component = self._templates.render_component("components/summary.bsml")
        write_component = self._templates.render_component("components/action-write.bsml")
        read_component = self._templates.render_component("components/action-read.bsml")
        metadata_markdown = self._metadata_markdown(record)

        action_nodes: list[dict[str, object]] = []
        for component in (write_component, read_component):
            if component.tag == "button":
                action_nodes.append(
                    {
                        "type": "button",
                        "label": component.text,
                        "command": component.attrs.get("command", ""),
                    }
                )

        return {
            "type": "container",
            "direction": "vertical",
            "classes": "inter-extension-communication-demo-screen-root",
            "children": [
                {"type": "text", "value": title_component.text},
                {"type": "text", "value": summary_component.text},
                {
                    "type": "container",
                    "direction": "horizontal",
                    "children": action_nodes,
                },
                {"type": "markdown", "value": metadata_markdown},
            ],
        }

    def _screen_template_text(
        self,
        relative_file: str,
        values: dict[str, str],
    ) -> str:
        return self._templates.render_template(relative_file, values)

    def _load_help_page(self, filename: str) -> str:
        if self._extension_root is None:
            raise RuntimeError(
                "inter-extension-communication-demo root is not set. "
                "fix: run the extension through the engine so the context provides its root."
            )
        return (self._extension_root / "resources" / "help" / filename).read_text(encoding="utf-8")
