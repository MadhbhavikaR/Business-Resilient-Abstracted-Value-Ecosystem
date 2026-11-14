"""Deterministic footer status composition with width budgeting."""

from __future__ import annotations

from brave_tui.tui_models.brave_tui_footer_icon_contribution import FooterIconContribution
from brave_tui.tui_models.brave_tui_status_contribution import StatusContribution
from brave_tui.tui_dashboard.brave_tui_text_layout_service import compose_triplet, trim_for_width


class FooterStatusLayout:
    """Builds footer status lines from runtime and extension contributions."""

    VALID_SLOTS = {"left", "center", "right"}

    def compose(
        self,
        message: str,
        runtime_center: str,
        key_hints: str,
        contributions: list[StatusContribution],
        icons: list[FooterIconContribution],
        width: int,
    ) -> str:
        line1 = self._compose_help_line(key_hints=key_hints, icons=icons, width=width)
        line2 = self._compose_status_line(
            message=message,
            runtime_center=runtime_center,
            contributions=contributions,
            width=width,
        )
        line3 = self._compose_icon_line(icons=icons, width=width)
        return "\n".join((line1, line2, line3))

    def _compose_help_line(
        self,
        key_hints: str,
        icons: list[FooterIconContribution],
        width: int,
    ) -> str:
        tooltip = self._active_icon_tooltip(icons)
        left = trim_for_width(key_hints.strip() or "Type / for commands. Enter: run.", max(10, width - 4))
        right = trim_for_width(tooltip, max(8, width // 3)) if tooltip else ""
        center_budget = max(0, width - len(left) - len(right) - 2)
        return compose_triplet(
            left=left,
            center=trim_for_width("", center_budget),
            right=right,
            width=width,
        )

    def _compose_status_line(
        self,
        message: str,
        runtime_center: str,
        contributions: list[StatusContribution],
        width: int,
    ) -> str:
        ordered = sorted(
            contributions,
            key=lambda item: (-item.priority, item.extension_id, item.slot, item.text),
        )
        left_text = self._join_tokens([item.text for item in ordered if item.text])
        center_text = runtime_center.strip()
        right_text = message.strip() if message and message.strip() else ""

        side_budget = max(10, width // 4)
        left = trim_for_width(left_text, side_budget)
        right_budget = side_budget
        if right_text and not center_text:
            right_budget = max(10, width - len(left) - 2)
        right = trim_for_width(right_text, right_budget) if right_text else ""
        center_budget = max(0, width - len(left) - len(right) - 2)
        center = trim_for_width(center_text, center_budget)

        return compose_triplet(
            left=left,
            center=center,
            right=right,
            width=width,
        )

    def _compose_icon_line(self, icons: list[FooterIconContribution], width: int) -> str:
        ordered = sorted(
            icons,
            key=lambda item: (-item.priority, item.extension_id, item.icon_id),
        )
        tokens: list[str] = []
        for item in ordered:
            marker = "●" if item.active else "○"
            value = item.value.strip()
            label = f"{item.icon} {value}".strip()
            tokens.append(f"{marker} {label}".strip())
        icon_text = self._join_tokens(tokens)
        return compose_triplet(
            left=trim_for_width(icon_text, width),
            center="",
            right="",
            width=width,
        )

    def _active_icon_tooltip(self, icons: list[FooterIconContribution]) -> str:
        if not icons:
            return ""
        ordered = sorted(
            icons,
            key=lambda item: (-item.priority, item.extension_id, item.icon_id),
        )
        active = [item for item in ordered if item.active and item.tooltip.strip()]
        if active:
            return active[0].tooltip.strip()
        for item in ordered:
            if item.tooltip.strip():
                return item.tooltip.strip()
        return ""

    def _join_tokens(self, tokens: list[str]) -> str:
        return " | ".join(token.strip() for token in tokens if token and token.strip())

    def _fit_tokens(self, tokens: list[str], budget: int) -> str:
        parts: list[str] = []
        for token in tokens:
            token = token.strip()
            if not token:
                continue
            candidate = " | ".join(parts + [token]) if parts else token
            if len(candidate) <= max(6, budget):
                parts.append(token)
                continue
            if not parts:
                return trim_for_width(token, max(6, budget))
            break
        return " | ".join(parts)
