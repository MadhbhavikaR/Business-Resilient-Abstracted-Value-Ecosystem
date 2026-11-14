"""Business service for tree-view component."""


class TreeViewComponentService:
    """Encapsulates tree-view specific business rules."""

    def component_name(self) -> str:
        """Return the public name of the tree-view component.

        Returns:
            The string ``"tree-view"``.

        """
        return "tree-view"
