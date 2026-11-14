"""Controller wiring for text_box component assets."""

from pathlib import Path


class TextBoxComponentController:
    """Owns component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the text-box component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the text-box BSML layout file.

        Returns:
            Path to ``text_box.bsml`` inside the component directory.

        """
        return self.root_path() / "text_box.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the text-box TCSS stylesheet file.

        Returns:
            Path to ``text_box.tcss`` inside the component directory.

        """
        return self.root_path() / "text_box.tcss"
