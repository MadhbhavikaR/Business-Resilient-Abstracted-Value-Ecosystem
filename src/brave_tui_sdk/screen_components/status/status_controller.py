"""Controller wiring for status component assets."""

from pathlib import Path


class StatusComponentController:
    """Owns status component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the status component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the status BSML layout file.

        Returns:
            Path to ``status.bsml`` inside the component directory.

        """
        return self.root_path() / "status.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the status TCSS stylesheet file.

        Returns:
            Path to ``status.tcss`` inside the component directory.

        """
        return self.root_path() / "status.tcss"
