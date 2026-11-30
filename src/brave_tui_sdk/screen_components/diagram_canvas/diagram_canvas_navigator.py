"""Moves a selection between regions of a diagram canvas."""

from __future__ import annotations

from collections.abc import Mapping

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_region import DiagramCanvasRegion

DIRECTIONS = ("left", "right", "up", "down")
_CROSS_WEIGHT = 2.0


class DiagramCanvasNavigator:
    """Find the region to select next. The functions do not hold state."""

    @staticmethod
    def neighbour(regions: Mapping[str, DiagramCanvasRegion], current: str, direction: str) -> str | None:
        """Return the nearest region in a direction, or None when there is none.

        A region counts as a neighbour when its centre lies beyond the current
        region in that direction. Regions that are close along the direction
        win. Regions that are far to the side lose.

        Args:
            regions: Regions keyed by item key.
            current: Key of the selected region.
            direction: One of ``left``, ``right``, ``up``, or ``down``.

        Returns:
            The key of the nearest region, or None.

        Raises:
            ValueError: The direction is unknown, or the current key is not in regions.

        """
        if direction not in DIRECTIONS:
            raise ValueError(
                f"direction must be one of {DIRECTIONS}, got {direction!r}. "
                f"fix: pass one of {', '.join(DIRECTIONS)}."
            )
        if current not in regions:
            raise ValueError(
                f"Region {current!r} is not on the canvas. fix: select a key from the regions list."
            )
        origin = regions[current]
        best_key: str | None = None
        best_score = float("inf")
        for key, region in regions.items():
            if key == current:
                continue
            along, across = _offsets(origin, region, direction)
            if along <= 0:
                continue
            score = along + _CROSS_WEIGHT * abs(across)
            if score < best_score:
                best_key, best_score = key, score
        return best_key

    @staticmethod
    def reading_order(regions: Mapping[str, DiagramCanvasRegion]) -> list[str]:
        """Return the keys from top to bottom and left to right. Tab uses this order."""
        ordered = sorted(regions.values(), key=lambda region: (region.y, region.x, region.key))
        return [region.key for region in ordered]

    @staticmethod
    def at(regions: Mapping[str, DiagramCanvasRegion], column: int, row: int) -> str | None:
        """Return the key of the region that covers a cell, or None."""
        for key, region in regions.items():
            if region.contains(column, row):
                return key
        return None


def _offsets(origin: DiagramCanvasRegion, region: DiagramCanvasRegion, direction: str) -> tuple[float, float]:
    """Return the distance along the direction and the distance across it."""
    if direction == "right":
        return region.centre_x - origin.centre_x, region.centre_y - origin.centre_y
    if direction == "left":
        return origin.centre_x - region.centre_x, region.centre_y - origin.centre_y
    if direction == "down":
        return region.centre_y - origin.centre_y, region.centre_x - origin.centre_x
    return origin.centre_y - region.centre_y, region.centre_x - origin.centre_x
