"""BSML + TCSS contract loader for extension screens."""

from __future__ import annotations

from pathlib import Path

from brave_tui_sdk.parser.bsml_xml import ParseError, parse_bsml_root


class BsmlScreenContract:
    """Load screen-local BSML/TCSS assets with local-first precedence."""

    def __init__(
        self,
        bsml_path: Path,
        tcss_path: Path,
        fallback_bsml_files: tuple[Path, ...],
    ) -> None:
        """Create a contract from explicit BSML and TCSS paths.

        Args:
            bsml_path: Screen-local BSML file. It takes precedence over fallbacks.
            tcss_path: Screen-local TCSS file.
            fallback_bsml_files: Shared BSML files read first. Their values are
                overridden by the screen-local file.

        """
        self._bsml_path = bsml_path
        self._tcss_path = tcss_path
        self._fallback_bsml_files = fallback_bsml_files
        self._values, self._attrs_by_id = self._load_values()

    @classmethod
    def from_screen_file(
        cls,
        screen_file: str | Path,
        *,
        fallback_bsml_files: tuple[Path, ...] = (),
    ) -> BsmlScreenContract:
        """Derive the BSML and TCSS paths from a screen Python file.

        A trailing ``_screen`` in the file stem is dropped. For example,
        ``login_screen.py`` maps to ``login.bsml`` and ``login.tcss``.

        Args:
            screen_file: Path to the screen module file.
            fallback_bsml_files: Shared BSML files used as lower-precedence sources.

        Returns:
            A contract bound to the sibling ``.bsml`` and ``.tcss`` files.

        """
        screen_path = Path(screen_file).resolve()
        stem = screen_path.stem
        base_name = stem[:-7] if stem.endswith("_screen") else stem
        bsml_path = screen_path.with_name(f"{base_name}.bsml")
        tcss_path = screen_path.with_name(f"{base_name}.tcss")
        return cls(
            bsml_path=bsml_path,
            tcss_path=tcss_path,
            fallback_bsml_files=fallback_bsml_files,
        )

    def required_css_text(self) -> str:
        """Return the TCSS text. The TCSS file must exist.

        Returns:
            The full TCSS file content.

        Raises:
            FileNotFoundError: If the screen TCSS file is missing.

        """
        if not self._tcss_path.exists():
            raise FileNotFoundError(f"Missing required TCSS contract: {self._tcss_path}")
        return self._tcss_path.read_text(encoding="utf-8")

    def css_text(self, default: str = "") -> str:
        """Return the TCSS text, or a default when the file is missing.

        Args:
            default: Value returned when the TCSS file does not exist.

        Returns:
            The TCSS file content, or ``default``.

        """
        if self._tcss_path.exists():
            return self._tcss_path.read_text(encoding="utf-8")
        return default

    def screen_text(self, element_id: str, default: str = "") -> str:
        """Return the text content of a BSML element.

        Args:
            element_id: The ``id`` attribute of the BSML element.
            default: Value returned when the element is missing or blank.

        Returns:
            The element text, or ``default``.

        """
        value = self._values.get(element_id, "")
        return value if value.strip() else default

    def screen_text_required(self, element_id: str) -> str:
        """Return the text content of a BSML element that must exist.

        Args:
            element_id: The ``id`` attribute of the BSML element.

        Returns:
            The element text.

        Raises:
            ValueError: If the element is missing or blank.

        """
        value = self._values.get(element_id, "")
        if not value.strip():
            raise ValueError(f"Missing required BSML text contract for id: {element_id}")
        return value

    def screen_attr(self, element_id: str, attr_name: str, default: str = "") -> str:
        """Return an attribute value of a BSML element.

        Args:
            element_id: The ``id`` attribute of the BSML element.
            attr_name: Name of the attribute to read.
            default: Value returned when the attribute is missing or blank.

        Returns:
            The attribute value, or ``default``.

        """
        attrs = self._attrs_by_id.get(element_id, {})
        value = attrs.get(attr_name, "")
        return value if value.strip() else default

    def screen_attr_required(self, element_id: str, attr_name: str) -> str:
        """Return an attribute value of a BSML element that must be set.

        Args:
            element_id: The ``id`` attribute of the BSML element.
            attr_name: Name of the attribute to read.

        Returns:
            The attribute value.

        Raises:
            ValueError: If the attribute is missing or blank.

        """
        attrs = self._attrs_by_id.get(element_id, {})
        value = attrs.get(attr_name, "")
        if not value.strip():
            raise ValueError(
                f"Missing required BSML attribute contract for id: {element_id}, attribute: {attr_name}"
            )
        return value

    def screen_format(self, element_id: str, default: str = "", **values: str | int) -> str:
        """Fill a BSML text template with values.

        Args:
            element_id: The ``id`` attribute of the BSML element holding the template.
            default: Template used when the element is missing. It is also used
                if the element template has an unknown token.
            **values: Values for the ``str.format`` placeholders.

        Returns:
            The formatted text.

        """
        template = self.screen_text(element_id, default)
        try:
            return template.format(**values)
        except KeyError:
            return default.format(**values)

    def screen_format_required(self, element_id: str, **values: str | int) -> str:
        """Fill a required BSML text template with values.

        Args:
            element_id: The ``id`` attribute of the BSML element holding the template.
            **values: Values for the ``str.format`` placeholders.

        Returns:
            The formatted text.

        Raises:
            ValueError: If the element is missing, blank, or has an unknown token.

        """
        template = self.screen_text_required(element_id)
        try:
            return template.format(**values)
        except KeyError as exc:
            raise ValueError(f"Missing format token in BSML text contract id: {element_id}") from exc

    def _load_values(self) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
        values: dict[str, str] = {}
        attrs_by_id: dict[str, dict[str, str]] = {}
        for fallback in self._fallback_bsml_files:
            text_values, attrs = self._read_bsml_ids(fallback)
            values.update(text_values)
            attrs_by_id.update(attrs)
        text_values, attrs = self._read_bsml_ids(self._bsml_path)
        values.update(text_values)
        attrs_by_id.update(attrs)
        return values, attrs_by_id

    @staticmethod
    def _read_bsml_ids(bsml_path: Path) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
        if not bsml_path.exists():
            return {}, {}
        try:
            # Parses only developer-owned BSML files shipped with the repo.
            root = parse_bsml_root(bsml_path.read_text(encoding="utf-8"))
        except ParseError as exc:
            raise ValueError(f"Invalid BSML contract: {bsml_path}") from exc

        values: dict[str, str] = {}
        attrs_by_id: dict[str, dict[str, str]] = {}
        for element in root.iter():
            element_id = str(element.attrib.get("id", "")).strip()
            if not element_id:
                continue
            attrs_by_id[element_id] = {
                str(key): str(value) for key, value in element.attrib.items() if str(key) != "id"
            }
            content = "".join(element.itertext())
            if content.strip():
                values[element_id] = content
        return values, attrs_by_id
