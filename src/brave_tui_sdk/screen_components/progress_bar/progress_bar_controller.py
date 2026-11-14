"""Controller wiring for progress_bar component assets."""

from pathlib import Path


class ProgressBarComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the progress-bar component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the progress-bar BSML layout file.

        Returns:
            Path to ``progress_bar.bsml`` inside the component directory.

        """
        return self.root_path() / "progress_bar.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the progress-bar TCSS stylesheet file.

        Returns:
            Path to ``progress_bar.tcss`` inside the component directory.

        """
        return self.root_path() / "progress_bar.tcss"
