"""Controller wiring for command-palette component assets."""

from pathlib import Path


class CommandPaletteComponentController:
    """Owns command-palette component asset paths."""

    def root_path(self) -> Path:
        """Return the directory that contains the command-palette component assets.

        Returns:
            Resolved path to the directory of this module.

        """
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        """Return the path to the command-palette BSML layout file.

        Returns:
            Path to ``command_palette.bsml`` inside the component directory.

        """
        return self.root_path() / "command_palette.bsml"

    def tcss_path(self) -> Path:
        """Return the path to the command-palette TCSS stylesheet file.

        Returns:
            Path to ``command_palette.tcss`` inside the component directory.

        """
        return self.root_path() / "command_palette.tcss"
