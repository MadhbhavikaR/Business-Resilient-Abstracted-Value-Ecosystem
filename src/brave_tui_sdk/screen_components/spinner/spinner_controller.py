"""Controller wiring for spinner component assets."""

from pathlib import Path


class SpinnerComponentController:
    """Owns spinner component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the spinner component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the spinner BSML layout file.

        Returns:
            Path to ``spinner.bsml`` inside the component directory.

        """
        return self.root_path() / "spinner.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the spinner TCSS stylesheet file.

        Returns:
            Path to ``spinner.tcss`` inside the component directory.

        """
        return self.root_path() / "spinner.tcss"
