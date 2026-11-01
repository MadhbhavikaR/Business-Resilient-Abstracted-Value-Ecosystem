"""Inter-extension communication demo extension."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError, field_validator

from brave_core_sdk import ExtensionContract, Output
from brave_tui_sdk.screen_templates import BsmlTemplateEngine
from inter_demo_screen.inter_demo_controller import InterDemoViewController
from services.inter_demo_sdk_service import InterDemoSdkService


class WriterSettings(BaseModel):
    """Validated configuration for file writer behavior."""

    message: str = Field(default="Hello from writer")
    file_name: str = Field(default="hello-shared.json")
    relative_output_dir: str = Field(default=".brave/examples/sdk-demo")

    @field_validator("message", "file_name", "relative_output_dir")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("value must not be empty")
        return text


class WriterRecord(BaseModel):
    """Structured metadata describing the written file."""

    path: str
    bytes: int
    sha256: str
    message: str
    generated_at: str


class ReaderReport(BaseModel):
    """Structured metadata + preview used for read capability/commands."""

    path: str
    bytes: int
    sha256: str
    message: str
    generated_at: str
    preview: str


@dataclass
class FileRecord:
    """Internal record used by writer and its shared service."""

    path: Path
    content: dict[str, object]
    sha256: str


class SharedFileStore:
    """Storage abstraction that writes and reads one deterministic JSON file."""

    def __init__(self, home_directory: Path, settings: WriterSettings) -> None:
        self._home_directory = home_directory
        self._settings = settings

    def write(self) -> FileRecord:
        output_dir = self._home_directory / self._settings.relative_output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / self._settings.file_name
        payload = {
            "message": self._settings.message,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "producer": "inter-extension-communication-demo",
        }
        encoded = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
        target.write_bytes(encoded)
        digest = hashlib.sha256(encoded).hexdigest()
        return FileRecord(path=target, content=payload, sha256=digest)


class SharedFileLocatorService:
    """Service published for other extensions that need hello-file metadata."""

    def __init__(self) -> None:
        self._record: FileRecord | None = None

    def update(self, record: FileRecord) -> None:
        self._record = record

    def get_record(self) -> FileRecord:
        if self._record is None:
            raise RuntimeError("shared demo file has not been generated yet")
        return self._record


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
        self._locator = SharedFileLocatorService()
        self._last_record: FileRecord | None = None
        self._view_controller = InterDemoViewController()
        self._templates = BsmlTemplateEngine(self._view_controller.root_path())

    def on_initialize(self, config=None) -> None:
        payload = dict(config or {})
        try:
            self._settings = WriterSettings.model_validate(payload)
        except ValidationError as error:
            raise ValueError(
                f"invalid inter-extension-communication-demo config: {error}"
            ) from error

    def run(self, context):  # noqa: ANN001 - extension contract hook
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

    def provide_services(self, context):  # noqa: ANN001 - extension contract hook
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
        self._sdk.status.set(
            self.name, "left", f"shared file ready: {record.path.name}", priority=5
        )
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
        record = self._require_record()
        if self._sdk is not None:
            self._sdk.runtime.show_workspace_layout_page(
                title=self._screen_template_text("components/title-screen.bsml", {}),
                layout=self._layout_from_bsml_components(record),
                previous_command="/inter-extension-demo:path",
                next_command="/inter-extension-demo:read",
            )
        footer = getattr(app, "set_footer_message", None)
        if callable(footer):
            footer("Rendered BSML component screen")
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
        return (Path(__file__).resolve().parent.parent / "resources" / "help" / filename).read_text(
            encoding="utf-8"
        )
