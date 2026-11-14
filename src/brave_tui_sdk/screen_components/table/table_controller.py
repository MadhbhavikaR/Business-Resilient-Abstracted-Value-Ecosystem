"""Controller wiring for table component assets."""

from pathlib import Path


class TableComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the table component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the table BSML layout file.

        Returns:
            Path to ``table.bsml`` inside the component directory.

        """
        return self.root_path() / "table.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the table TCSS stylesheet file.

        Returns:
            Path to ``table.tcss`` inside the component directory.

        """
        return self.root_path() / "table.tcss"
