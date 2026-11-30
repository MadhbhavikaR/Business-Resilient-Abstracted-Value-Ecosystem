"""Row positions of the layers and the lanes between them."""

from __future__ import annotations


class CanvasFlowPlacement:
    """Compute the top row of every layer and the first lane row of every gap.

    Each gap keeps ``pad`` rows of space around its lanes. A subgraph box
    needs this space above and below its nodes.
    """

    @staticmethod
    def place(
        thickness: list[int],
        lane_counts: list[int],
        pad: int,
        label_rows: list[int],
    ) -> tuple[list[int], list[int]]:
        """Return the layer tops and the first lane row of each gap.

        Args:
            thickness: Height of each layer in rows.
            lane_counts: Number of lanes in each gap. Its length is one less than
                ``thickness``.
            pad: Rows kept free above and below the lanes of a gap.
            label_rows: Extra rows that give a labelled edge a vertical run in each gap.
                Its length matches ``lane_counts``.

        Returns:
            The top row of each layer, and the first lane row of each gap.

        """
        tops = [pad]
        lane_base: list[int] = []
        for index, rows in enumerate(thickness):
            top = tops[index]
            bottom = top + rows - 1
            if index < len(lane_counts):
                lane_base.append(bottom + pad + 1)
                gap = 2 * pad + lane_counts[index] + 1 + label_rows[index]
                tops.append(top + rows + gap)
        return tops, lane_base
