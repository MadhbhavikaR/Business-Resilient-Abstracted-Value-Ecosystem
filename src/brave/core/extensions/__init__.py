"""Extension discovery, loading and lifecycle services for the BRAVE core."""

from brave_core_sdk.cli_extension_contract import CliExtensionContract
from brave_core_sdk.cli_invocation import CliInvocation
from brave_core_sdk.extension import ExtensionContract
from brave.core.extensions.dependency import ExtensionDependency
from brave.core.extensions.discovery import discover_extensions
from brave.core.extensions.lifecycle import ExtensionLifecycle
from brave.core.extensions.loader import load_extension
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.registry import ExtensionRegistry
from brave.core.extensions.resolution import build_extension_registry_from_sources

__all__ = [
    "CliExtensionContract",
    "CliInvocation",
    "ExtensionContract",
    "ExtensionDependency",
    "ExtensionLifecycle",
    "ExtensionManifest",
    "ExtensionRegistry",
    "build_extension_registry_from_sources",
    "discover_extensions",
    "load_extension",
]
