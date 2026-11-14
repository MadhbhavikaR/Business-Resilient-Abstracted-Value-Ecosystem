"""Controller wiring for alert component assets."""

from pathlib import Path


class AlertComponentController:
    """Owns alert component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the alert component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the alert BSML layout file.

        Returns:
            Path to ``alert.bsml`` inside the component directory.

        """
        return self.root_path() / "alert.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the alert TCSS stylesheet file.

        Returns:
            Path to ``alert.tcss`` inside the component directory.

        """
        return self.root_path() / "alert.tcss"
