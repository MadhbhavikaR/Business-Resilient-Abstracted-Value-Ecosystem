"""Controller wiring for badge component assets."""

from pathlib import Path


class BadgeComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the badge component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the badge BSML layout file.

        Returns:
            Path to ``badge.bsml`` inside the component directory.

        """
        return self.root_path() / "badge.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the badge TCSS stylesheet file.

        Returns:
            Path to ``badge.tcss`` inside the component directory.

        """
        return self.root_path() / "badge.tcss"
