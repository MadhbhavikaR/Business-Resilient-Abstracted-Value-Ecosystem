"""Controller wiring for sparkline component assets."""

from pathlib import Path


class SparklineComponentController:
    """Owns sparkline component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the sparkline component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the sparkline BSML layout file.

        Returns:
            Path to ``sparkline.bsml`` inside the component directory.

        """
        return self.root_path() / "sparkline.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the sparkline TCSS stylesheet file.

        Returns:
            Path to ``sparkline.tcss`` inside the component directory.

        """
        return self.root_path() / "sparkline.tcss"
