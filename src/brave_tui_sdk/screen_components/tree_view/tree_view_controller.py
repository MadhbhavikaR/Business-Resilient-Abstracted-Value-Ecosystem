"""Controller wiring for tree-view component assets."""

from pathlib import Path


class TreeViewComponentController:
    """Owns tree-view component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the tree-view component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the tree-view BSML layout file.

        Returns:
            Path to ``tree_view.bsml`` inside the component directory.

        """
        return self.root_path() / "tree_view.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the tree-view TCSS stylesheet file.

        Returns:
            Path to ``tree_view.tcss`` inside the component directory.

        """
        return self.root_path() / "tree_view.tcss"
