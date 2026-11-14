"""Controller wiring for list component assets."""

from pathlib import Path


class ListComponentController:
    """Owns list component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the list component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the list BSML layout file.

        Returns:
            Path to ``list.bsml`` inside the component directory.

        """
        return self.root_path() / "list.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the list TCSS stylesheet file.

        Returns:
            Path to ``list.tcss`` inside the component directory.

        """
        return self.root_path() / "list.tcss"
