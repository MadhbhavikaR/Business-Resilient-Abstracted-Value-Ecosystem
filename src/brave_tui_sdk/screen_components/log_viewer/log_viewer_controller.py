"""Controller wiring for log-viewer component assets."""

from pathlib import Path


class LogViewerComponentController:
    """Owns log-viewer component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the log-viewer component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the log-viewer BSML layout file.

        Returns:
            Path to ``log_viewer.bsml`` inside the component directory.

        """
        return self.root_path() / "log_viewer.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the log-viewer TCSS stylesheet file.

        Returns:
            Path to ``log_viewer.tcss`` inside the component directory.

        """
        return self.root_path() / "log_viewer.tcss"
