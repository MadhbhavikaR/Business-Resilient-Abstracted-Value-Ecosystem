"""Platform-only extension commands; the developer CLI lives in ``brave_core_sdk.extension_cli``."""

from brave.extension_cli.extension_local_runner import ExtensionLocalRunner

__all__ = ["ExtensionLocalRunner"]
