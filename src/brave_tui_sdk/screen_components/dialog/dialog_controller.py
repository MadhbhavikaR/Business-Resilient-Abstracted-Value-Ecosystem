"""Controller wiring for dialog component assets."""

from pathlib import Path


class DialogComponentController:
    """Owns dialog component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the dialog component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the dialog BSML layout file.

        Returns:
            Path to ``dialog.bsml`` inside the component directory.

        """
        return self.root_path() / "dialog.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the dialog TCSS stylesheet file.

        Returns:
            Path to ``dialog.tcss`` inside the component directory.

        """
        return self.root_path() / "dialog.tcss"
