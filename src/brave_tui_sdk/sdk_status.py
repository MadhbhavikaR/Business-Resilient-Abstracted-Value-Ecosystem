"""SDK namespace for footer/header status contributions."""

from __future__ import annotations


class TuiSdkStatus:
    """Status contribution methods exposed to extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

    def set(
        self,
        extension_id: str,
        slot: str,
        text: str,
        priority: int = 0,
        context: str = "global",
    ) -> None:
        """Create or update one status slot contribution.

        Args:
            extension_id: Owning extension name.
            slot: Slot key from the current footer layout.
            text: Rendered status text.
            priority: Higher values win when multiple entries share a slot.
            context: Optional scope label used by runtime policies.

        """
        self._runtime.set_status_contribution(
            extension_id=extension_id,
            slot=slot,
            text=text,
            priority=priority,
            context=context,
        )

    def clear(self, extension_id: str, slot: str | None = None) -> None:
        """Clear one status slot or all slots for an extension."""
        self._runtime.clear_status_contribution(extension_id=extension_id, slot=slot)

    def set_icon(
        self,
        extension_id: str,
        icon_id: str,
        icon: str,
        value: str,
        tooltip: str,
        active: bool = True,
        priority: int = 0,
        context: str = "global",
    ) -> None:
        """Create or update one footer icon contribution.

        Args:
            extension_id: Owning extension name.
            icon_id: Stable icon key within the extension scope.
            icon: Icon glyph/label rendered in footer line 3.
            value: Value text rendered beside the icon.
            tooltip: Mandatory tooltip projected into footer line 1.
            active: Whether the icon is active.
            priority: Higher values win for tooltip projection ordering.
            context: Optional scope label used by runtime policies.

        """
        self._runtime.set_status_icon(
            extension_id=extension_id,
            icon_id=icon_id,
            icon=icon,
            value=value,
            tooltip=tooltip,
            active=active,
            priority=priority,
            context=context,
        )

    def clear_icon(self, extension_id: str, icon_id: str | None = None) -> None:
        """Clear one footer icon or all footer icons for an extension."""
        self._runtime.clear_status_icon(extension_id=extension_id, icon_id=icon_id)
