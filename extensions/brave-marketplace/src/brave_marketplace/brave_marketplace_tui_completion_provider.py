"""Completion provider for brave-marketplace slash commands."""

from __future__ import annotations

from dataclasses import dataclass

from brave_core_sdk import CompletionItem
from brave_marketplace_services.brave_marketplace_service import MarketplaceService

_LIST_COMMAND = "/marketplace:list"
_PULL_COMMAND = "/marketplace:pull"
_INSTALL_COMMAND = "/marketplace:install"
_UNINSTALL_COMMAND = "/marketplace:uninstall"


@dataclass(frozen=True)
class MarketplaceCompletionProvider:
    """Suggest argument tokens for marketplace slash commands."""

    service: MarketplaceService

    def complete(self, command_token: str, suffix_text: str) -> tuple[CompletionItem, ...]:
        """Return command argument suggestions."""

        token = str(command_token).strip()
        if token not in {
            _LIST_COMMAND,
            _PULL_COMMAND,
            _INSTALL_COMMAND,
            _UNINSTALL_COMMAND,
        }:
            return ()
        typed = str(suffix_text or "").strip()
        candidates: list[CompletionItem] = []
        if token in {_LIST_COMMAND, _PULL_COMMAND} and "source=" not in typed:
            for source in self.service.list_sources():
                candidates.append(
                    CompletionItem(
                        value=f"source={source['name']}",
                        description="Marketplace source",
                    )
                )
        if token in {_LIST_COMMAND, _PULL_COMMAND, _INSTALL_COMMAND} and "refresh=" not in typed:
            candidates.extend(
                CompletionItem(value=f"refresh={value}", description="Refresh catalog")
                for value in self.service.bool_values()
            )
        if token == _PULL_COMMAND and "install=" not in typed:
            candidates.extend(
                CompletionItem(value=f"install={value}", description="Install after pull")
                for value in self.service.bool_values()
            )
        if token in {_PULL_COMMAND, _INSTALL_COMMAND, _UNINSTALL_COMMAND} and "name=" not in typed:
            for name in self.service.cached_extension_names():
                candidates.append(
                    CompletionItem(
                        value=f"name={name}",
                        description="Extension name",
                    )
                )
        if token == _UNINSTALL_COMMAND and "mode=" not in typed:
            candidates.extend(
                CompletionItem(value=f"mode={value}", description="Uninstall mode")
                for value in self.service.uninstall_modes()
            )
        return tuple(candidates)
