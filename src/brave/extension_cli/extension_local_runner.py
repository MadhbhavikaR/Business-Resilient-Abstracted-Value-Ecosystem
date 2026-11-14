"""Load one extension locally through the BRAVE platform and print its outputs."""

from __future__ import annotations

from pathlib import Path

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError


class ExtensionLocalRunner:
    """Start the platform with only this extension and print each output."""

    def run(self, root: Path, log_level: str = "warning") -> int:
        """Run the extension in ``root`` once and return a process exit code."""
        # Imported here: brave.app_runner imports the extension CLI, so a module-level import is circular.
        from brave.app_runner import AppRunner

        try:
            _, outputs = AppRunner().run_platform([str(root)], log_level=log_level)
        except Exception as exc:
            raise ExtensionCliError(
                message=f"extension failed to start: {exc}",
                fix=("Run 'brave-core-sdk extension validate' to find the manifest or entry point problem."),
            ) from exc
        for output in outputs:
            print(f"[{output.type_name}] {output.payload}")
        return 0
