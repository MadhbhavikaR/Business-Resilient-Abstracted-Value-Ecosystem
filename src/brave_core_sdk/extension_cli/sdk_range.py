"""Version range helpers for the brave-core-sdk compatibility check."""

from __future__ import annotations

from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import InvalidVersion, Version


def default_sdk_range(sdk_version: str) -> str:
    """Return the compatible range for one SDK version.

    For ``0.1.0`` the result is ``>=0.1,<0.2``. For ``2.3.0`` the result is
    ``>=2.3,<3.0``. Both allow patch releases of the same minor line.
    """
    version = Version(sdk_version)
    if version.major == 0:
        return f">=0.{version.minor},<0.{version.minor + 1}"
    return f">={version.major}.{version.minor},<{version.major + 1}.0"


def sdk_range_problem(range_text: str, sdk_version: str) -> str | None:
    """Return why ``range_text`` does not accept ``sdk_version``, or ``None`` if it does.

    The range is a PEP 440 specifier set such as ``>=0.1,<0.2``.
    """
    try:
        specifiers = SpecifierSet(range_text)
    except InvalidSpecifier:
        return f"'{range_text}' is not a valid version range"
    try:
        Version(sdk_version)
    except InvalidVersion:
        return f"SDK version '{sdk_version}' is not a valid version"
    if specifiers.contains(sdk_version, prereleases=True):
        return None
    return f"installed brave-core-sdk {sdk_version} does not satisfy '{range_text}'"
