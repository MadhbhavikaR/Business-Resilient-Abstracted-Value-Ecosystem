"""Lane assignment for the bent pieces that cross one gap."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_route_piece import CanvasRoutePiece


class CanvasLaneAllocator:
    """Assign lanes with a greedy interval colouring.

    Two bent pieces share a lane only when their column spans do not touch.
    """

    @staticmethod
    def allocate(pieces: list[CanvasRoutePiece]) -> int:
        """Set ``lane`` on every bent piece and return the number of lanes used.

        Args:
            pieces: Pieces that cross one gap. Straight pieces are skipped.

        """
        bent = sorted((p for p in pieces if not p.straight), key=lambda p: p.span)
        last_hi: list[int] = []
        for piece in bent:
            low, high = piece.span
            for index, end in enumerate(last_hi):
                if end < low:
                    last_hi[index] = high
                    piece.lane = index
                    break
            else:
                last_hi.append(high)
                piece.lane = len(last_hi) - 1
        return len(last_hi)
