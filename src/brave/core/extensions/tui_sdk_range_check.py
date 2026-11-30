"""Load-time check of the installed brave-tui-sdk against an extension's declared range."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, distribution, version

from packaging.specifiers import SpecifierSet
from packaging.version import Version

from brave.core.exceptions.extension_load_error import ExtensionLoadError
from brave.core.extensions.manifest import ExtensionManifest

_TUI_SDK_DISTRIBUTION = "brave-tui-sdk"


class TuiSdkRangeCheck:
    """Raise when the installed brave-tui-sdk is outside the manifest's ``tui_sdk`` range."""

    def check(self, manifest: ExtensionManifest) -> None:
        if not manifest.tui_sdk:
            return

        try:
            installed = version(_TUI_SDK_DISTRIBUTION)
        except PackageNotFoundError as exc:
            raise ExtensionLoadError(
                f"extension '{manifest.name}' declares tui_sdk '{manifest.tui_sdk}' but "
                f"{_TUI_SDK_DISTRIBUTION} is not installed. fix: install {_TUI_SDK_DISTRIBUTION}"
            ) from exc

        if Version(installed) in SpecifierSet(manifest.tui_sdk):
            return

        location = distribution(_TUI_SDK_DISTRIBUTION).locate_file("")
        raise ExtensionLoadError(
            f"extension '{manifest.name}' requires {_TUI_SDK_DISTRIBUTION} '{manifest.tui_sdk}' but "
            f"{installed} is loaded from {location}. fix: install a matching "
            f"{_TUI_SDK_DISTRIBUTION} or change tui_sdk in the extension manifest"
        )
