"""Intermediate representation for parsed UI markup."""

from dataclasses import dataclass, field


@dataclass(slots=True)
class UINode:
    """One element in the parsed UI tree."""

    tag: str
    attrs: dict[str, str]
    children: list["UINode | str"] = field(default_factory=list)

    @property
    def element_id(self) -> str | None:
        """Return the optional element ID."""
        return self.attrs.get("id")
